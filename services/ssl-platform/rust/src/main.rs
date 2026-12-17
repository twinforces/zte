//! rustls (ring) reject-invalid. Not OS libssl. Python uses OpenSSL.
mod wycheproof;

use rcgen::{
    BasicConstraints, Certificate, CertificateParams, DistinguishedName, DnType, IsCa, SanType,
};
use rustls::pki_types::{CertificateDer, PrivateKeyDer, PrivatePkcs8KeyDer, ServerName};
use rustls::{ClientConfig, ClientConnection, RootCertStore, ServerConfig, ServerConnection, StreamOwned};
use serde::Serialize;
use std::io::{Read, Write};
use std::net::{IpAddr, Ipv4Addr, TcpListener, TcpStream};
use std::sync::Arc;
use std::thread;

#[derive(Serialize)]
struct Report {
    #[serde(rename = "@type")]
    type_name: &'static str,
    ok: bool,
    provider: &'static str,
    rustls: Handshake,
    wycheproof: wycheproof::WycheproofReport,
    note: &'static str,
}

#[derive(Serialize)]
struct Handshake {
    valid_handshake: bool,
    invalid_signature_rejected: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    invalid_signature_error: Option<String>,
}

fn main() {
    let _ = rustls::crypto::ring::default_provider().install_default();
    let (ok_hs, hs) = match run_handshakes() {
        Ok(h) => (h.valid_handshake && h.invalid_signature_rejected, h),
        Err(e) => {
            eprintln!("{e}");
            std::process::exit(2);
        }
    };
    let wp = wycheproof::run();
    let rep = Report {
        type_name: "ZTE.SslPlatformRust",
        ok: ok_hs && wp.ok,
        provider: "rustls/ring",
        rustls: hs,
        wycheproof: wp,
        note: "Invalid signatures must fail. rustls is not OS libssl. Python ssl is OpenSSL.",
    };
    serde_json::to_writer(std::io::stdout(), &rep).ok();
    println!();
    if !rep.ok {
        std::process::exit(1);
    }
}

fn run_handshakes() -> Result<Handshake, String> {
    let (ca_der, leaf_der, key_der) = mint()?;
    let mut bad = leaf_der.clone();
    if let Some(b) = bad.last_mut() {
        *b ^= 0xff;
    }
    let good = handshake(&ca_der, &leaf_der, &key_der).map_err(|e| format!("valid handshake failed: {e}"))?;
    if !good {
        return Err("valid handshake failed".into());
    }
    let bad_ok = handshake(&ca_der, &bad, &key_der);
    let (rejected, err) = match bad_ok {
        Ok(true) => (false, Some("handshake succeeded with a tampered signature".into())),
        Ok(false) => (true, Some("handshake returned without TLS".into())),
        Err(e) => (true, Some(e)),
    };
    Ok(Handshake {
        valid_handshake: true,
        invalid_signature_rejected: rejected,
        invalid_signature_error: err,
    })
}

fn mint() -> Result<(Vec<u8>, Vec<u8>, Vec<u8>), String> {
    let mut ca_params = CertificateParams::new(vec![]);
    ca_params.is_ca = IsCa::Ca(BasicConstraints::Unconstrained);
    let mut dn = DistinguishedName::new();
    dn.push(DnType::CommonName, "zte-ssl-ca");
    ca_params.distinguished_name = dn;
    let ca = Certificate::from_params(ca_params).map_err(|e| e.to_string())?;

    let mut leaf_params = CertificateParams::new(vec!["localhost".into()]);
    leaf_params
        .subject_alt_names
        .push(SanType::IpAddress(IpAddr::V4(Ipv4Addr::LOCALHOST)));
    let mut ldn = DistinguishedName::new();
    ldn.push(DnType::CommonName, "zte-ssl-leaf");
    leaf_params.distinguished_name = ldn;
    let leaf = Certificate::from_params(leaf_params).map_err(|e| e.to_string())?;
    let leaf_der = leaf.serialize_der_with_signer(&ca).map_err(|e| e.to_string())?;
    let key_der = leaf.serialize_private_key_der();
    let ca_der = ca.serialize_der().map_err(|e| e.to_string())?;
    Ok((ca_der, leaf_der, key_der))
}

fn handshake(ca: &[u8], leaf: &[u8], key: &[u8]) -> Result<bool, String> {
    let listener = TcpListener::bind("127.0.0.1:0").map_err(|e| e.to_string())?;
    let addr = listener.local_addr().map_err(|e| e.to_string())?;
    let ca_d = CertificateDer::from(ca.to_vec());
    let leaf_d = CertificateDer::from(leaf.to_vec());
    let key_d = PrivateKeyDer::Pkcs8(PrivatePkcs8KeyDer::from(key.to_vec()));
    let certs = vec![leaf_d, ca_d.clone()];
    thread::spawn(move || {
        let Ok((sock, _)) = listener.accept() else {
            return;
        };
        let Ok(cfg) = ServerConfig::builder()
            .with_no_client_auth()
            .with_single_cert(certs, key_d)
        else {
            return;
        };
        let Ok(conn) = ServerConnection::new(Arc::new(cfg)) else {
            return;
        };
        let mut stream = StreamOwned::new(conn, sock);
        let _ = stream.write(&[1]);
        let mut buf = [0u8; 8];
        let _ = stream.read(&mut buf);
    });

    let mut roots = RootCertStore::empty();
    roots.add(ca_d).map_err(|e| e.to_string())?;
    let cfg = ClientConfig::builder()
        .with_root_certificates(roots)
        .with_no_client_auth();
    let name = ServerName::try_from("localhost").map_err(|e| e.to_string())?;
    let conn = ClientConnection::new(Arc::new(cfg), name).map_err(|e| e.to_string())?;
    let sock = TcpStream::connect(addr).map_err(|e| e.to_string())?;
    let mut stream = StreamOwned::new(conn, sock);
    match stream.write(&[1]) {
        Ok(_) => Ok(true),
        Err(e) => Err(e.to_string()),
    }
}
