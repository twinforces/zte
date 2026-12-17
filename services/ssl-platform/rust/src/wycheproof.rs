use ring::signature::{self, UnparsedPublicKey};
use serde::Deserialize;

const ECDSA: &str = include_str!("../../go/testdata/wycheproof/ecdsa_secp256r1_sha256_test.json");
const RSA: &str = include_str!("../../go/testdata/wycheproof/rsa_signature_2048_sha256_test.json");

#[derive(Deserialize)]
struct File {
    #[serde(rename = "testGroups")]
    test_groups: Vec<Group>,
}

#[derive(Deserialize)]
struct Group {
    sha: String,
    #[serde(rename = "publicKey")]
    public_key: Option<Pub>,
    tests: Vec<Case>,
}

#[derive(Deserialize)]
struct Pub {
    uncompressed: Option<String>,
    modulus: Option<String>,
    #[serde(rename = "publicExponent")]
    public_exponent: Option<String>,
}

#[derive(Deserialize)]
struct Case {
    #[serde(rename = "tcId")]
    tc_id: i32,
    comment: String,
    msg: String,
    sig: String,
    result: String,
}

#[derive(serde::Serialize, Default)]
pub struct DriverReport {
    pub valid_ok: i32,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub valid_fail: Vec<i32>,
    pub invalid_rejected: i32,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub invalid_accepted: Vec<i32>,
    pub acceptable: i32,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub first_failures: Vec<String>,
}

impl DriverReport {
    pub fn ok(&self) -> bool {
        self.valid_fail.is_empty() && self.invalid_accepted.is_empty()
    }
}

#[derive(serde::Serialize)]
pub struct SuiteReport {
    pub file: String,
    pub rustls: DriverReport,
}

#[derive(serde::Serialize)]
pub struct WycheproofReport {
    pub ok: bool,
    pub source: String,
    pub suites: Vec<SuiteReport>,
    pub summary: String,
}

pub fn run() -> WycheproofReport {
    let files = [
        ("ecdsa_secp256r1_sha256_test.json", ECDSA),
        ("rsa_signature_2048_sha256_test.json", RSA),
    ];
    let mut suites = Vec::new();
    let mut ok = true;
    for (name, raw) in files {
        let suite = run_file(name, raw);
        if !suite.rustls.ok() {
            ok = false;
        }
        suites.push(suite);
    }
    WycheproofReport {
        ok,
        source: "C2SP/wycheproof testdata/wycheproof (Apache-2.0)".into(),
        suites,
        summary: if ok {
            "valid verified; invalid rejected (rustls/ring)".into()
        } else {
            "a public Wycheproof vector disagreed with rustls/ring".into()
        },
    }
}

fn run_file(name: &str, raw: &str) -> SuiteReport {
    let file: File = match serde_json::from_str(raw) {
        Ok(f) => f,
        Err(e) => {
            return SuiteReport {
                file: name.into(),
                rustls: DriverReport {
                    first_failures: vec![e.to_string()],
                    valid_fail: vec![0],
                    ..DriverReport::default()
                },
            };
        }
    };
    let mut d = DriverReport::default();
    for g in file.test_groups {
        if !g.sha.to_uppercase().replace('-', "").eq("SHA256") {
            d.first_failures.push(format!("hash {}", g.sha));
            continue;
        }
        let ecdsa = name.contains("ecdsa");
        let ecdsa_pt = if ecdsa {
            match g
                .public_key
                .as_ref()
                .and_then(|p| p.uncompressed.as_ref())
                .map(|h| hex::decode(h))
            {
                Some(Ok(b)) => Some(b),
                Some(Err(e)) => {
                    d.first_failures.push(e);
                    continue;
                }
                None => {
                    d.first_failures.push("missing uncompressed P-256 point".into());
                    continue;
                }
            }
        } else {
            None
        };
        let rsa_ne = if !ecdsa {
            match (
                g.public_key.as_ref().and_then(|p| p.modulus.as_ref()),
                g.public_key.as_ref().and_then(|p| p.public_exponent.as_ref()),
            ) {
                (Some(n), Some(e)) => match (hex::decode(n), hex::decode(e)) {
                    (Ok(n), Ok(e)) => Some((n, e)),
                    (Err(e), _) | (_, Err(e)) => {
                        d.first_failures.push(e);
                        continue;
                    }
                },
                _ => {
                    d.first_failures.push("missing RSA n,e".into());
                    continue;
                }
            }
        } else {
            None
        };
        for t in g.tests {
            if t.result == "acceptable" {
                d.acceptable += 1;
                continue;
            }
            let msg = match hex::decode(&t.msg) {
                Ok(b) => b,
                Err(e) => {
                    note_fail(&mut d, &t, e.to_string());
                    continue;
                }
            };
            let sig = match hex::decode(&t.sig) {
                Ok(b) => b,
                Err(e) => {
                    note_fail(&mut d, &t, e.to_string());
                    continue;
                }
            };
            let verified = if ecdsa {
                verify_ecdsa(ecdsa_pt.as_ref().unwrap(), &msg, &sig)
            } else {
                let (n, e) = rsa_ne.as_ref().unwrap();
                verify_rsa(n, e, &msg, &sig)
            };
            record(&mut d, &t, verified);
        }
    }
    SuiteReport {
        file: name.into(),
        rustls: d,
    }
}

fn verify_ecdsa(pt: &[u8], msg: &[u8], sig: &[u8]) -> bool {
    UnparsedPublicKey::new(&signature::ECDSA_P256_SHA256_ASN1, pt)
        .verify(msg, sig)
        .is_ok()
}

fn verify_rsa(n: &[u8], e: &[u8], msg: &[u8], sig: &[u8]) -> bool {
    let n = trim_be(n);
    let e = trim_be(e);
    let key = signature::RsaPublicKeyComponents { n: n, e: e };
    key.verify(&signature::RSA_PKCS1_2048_8192_SHA256, msg, sig)
        .is_ok()
}

fn trim_be(b: &[u8]) -> &[u8] {
    let i = b.iter().position(|x| *x != 0).unwrap_or(b.len().saturating_sub(1));
    &b[i..]
}

fn record(d: &mut DriverReport, t: &Case, verified: bool) {
    match t.result.as_str() {
        "valid" => {
            if verified {
                d.valid_ok += 1;
            } else {
                d.valid_fail.push(t.tc_id);
                push_fail(d, format!("tcId {} valid not accepted: {}", t.tc_id, t.comment));
            }
        }
        "invalid" => {
            if !verified {
                d.invalid_rejected += 1;
            } else {
                d.invalid_accepted.push(t.tc_id);
                push_fail(d, format!("tcId {} invalid accepted: {}", t.tc_id, t.comment));
            }
        }
        _ => {}
    }
}

fn note_fail(d: &mut DriverReport, t: &Case, err: String) {
    if t.result == "valid" {
        d.valid_fail.push(t.tc_id);
    } else {
        d.invalid_accepted.push(t.tc_id);
    }
    push_fail(d, format!("tcId {}: {}", t.tc_id, err));
}

fn push_fail(d: &mut DriverReport, s: String) {
    if d.first_failures.len() < 8 {
        d.first_failures.push(s);
    }
}

mod hex {
    pub fn decode(s: &str) -> Result<Vec<u8>, String> {
        if s.len() % 2 != 0 {
            return Err("odd hex".into());
        }
        (0..s.len())
            .step_by(2)
            .map(|i| u8::from_str_radix(&s[i..i + 2], 16).map_err(|e| e.to_string()))
            .collect()
    }
}
