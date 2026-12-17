//! Audit CQRS HTTP in Rust. Python is tests only.
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::env;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::time::{SystemTime, UNIX_EPOCH};

struct Store {
    reports: Vec<Value>,
    samples: HashMap<String, Value>,
    biases: HashMap<String, Value>,
}

fn utc_now() -> String {
    let secs = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_secs();
    format!("1970-01-01T{:02}:{:02}:{:02}Z", (secs / 3600) % 24, (secs / 60) % 60, secs % 60)
}

fn uuidv7() -> String {
    let ms = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_millis();
    format!("0190{ms:024x}")
}

fn permute_rla(ids: &[String], seed: &str) -> Vec<String> {
    let mut out = ids.to_vec();
    let n = out.len();
    for i in (1..n).rev() {
        let d = Sha256::digest(format!("zte-rla:{seed}:{i}").as_bytes());
        let j = u64::from_be_bytes(d[..8].try_into().unwrap()) as usize % (i + 1);
        out.swap(i, j);
    }
    out
}

fn comparison_n(alpha: f64, margin: f64, universe: usize) -> Result<usize, &'static str> {
    if !(alpha > 0.0 && alpha < 1.0) {
        return Err("alpha_knob");
    }
    if !(margin > 0.0 && margin <= 1.0) {
        return Err("diluted_margin");
    }
    if universe < 1 {
        return Err("empty_universe");
    }
    let mut n = (alpha.ln() / (1.0 - margin).ln()).ceil() as usize;
    if n < 1 {
        n = 1;
    }
    Ok(n.min(universe))
}

fn order_sha(order: &[String]) -> String {
    format!("{:x}", Sha256::digest(serde_json::to_vec(order).unwrap()))
}

fn write_http(stream: &mut TcpStream, status: u16, reason: &str, headers: &[(&str, &str)], body: &[u8]) {
    zte_timer::set_status(status);
    let mut h = format!("HTTP/1.1 {status} {reason}\r\nContent-Length: {}\r\nConnection: close\r\n", body.len());
    for (k, v) in headers {
        h.push_str(&format!("{k}: {v}\r\n"));
    }
    h.push_str("\r\n");
    let _ = stream.write_all(h.as_bytes());
    let _ = stream.write_all(body);
}

fn write_json(stream: &mut TcpStream, status: u16, v: &Value) {
    let extra = if status == 200 {
        vec![("Content-Type", "application/json"), ("Cache-Control", "no-store")]
    } else {
        vec![("Content-Type", "application/json")]
    };
    let reason = match status {
        200 => "OK",
        400 => "Bad Request",
        404 => "Not Found",
        409 => "Conflict",
        _ => "Error",
    };
    write_http(stream, status, reason, &extra, v.to_string().as_bytes());
}

fn err(stream: &mut TcpStream, status: u16, code: &str, message: &str) {
    write_json(stream, status, &json!({"@type":"ZTE.Error","code":code,"message":message}));
}

fn s(v: Option<&Value>) -> String {
    v.and_then(|x| x.as_str()).unwrap_or("").to_string()
}

fn read_req(stream: &mut TcpStream) -> Option<(String, String, HashMap<String, String>, Vec<u8>)> {
    let mut buf = Vec::new();
    let mut tmp = [0u8; 8192];
    loop {
        let n = stream.read(&mut tmp).ok()?;
        if n == 0 {
            break;
        }
        buf.extend_from_slice(&tmp[..n]);
        if buf.windows(4).any(|w| w == b"\r\n\r\n") {
            break;
        }
    }
    let pos = buf.windows(4).position(|w| w == b"\r\n\r\n")?;
    let head = String::from_utf8_lossy(&buf[..pos]).to_string();
    let mut lines = head.split("\r\n");
    let req = lines.next()?;
    let mut parts = req.splitn(3, ' ');
    let method = parts.next()?.to_string();
    let path = parts.next()?.to_string();
    let mut headers = HashMap::new();
    for line in lines {
        if let Some((k, v)) = line.split_once(':') {
            headers.insert(k.trim().to_ascii_lowercase(), v.trim().to_string());
        }
    }
    let want = headers.get("content-length").and_then(|x| x.parse::<usize>().ok()).unwrap_or(0);
    let mut body = buf[pos + 4..].to_vec();
    while body.len() < want {
        let n = stream.read(&mut tmp).ok()?;
        if n == 0 {
            break;
        }
        body.extend_from_slice(&tmp[..n]);
    }
    body.truncate(want);
    Some((method, path, headers, body))
}

fn unique(ids: &[String]) -> Vec<String> {
    let mut seen = HashMap::new();
    let mut out = Vec::new();
    for id in ids {
        if seen.insert(id.clone(), true).is_none() {
            out.push(id.clone());
        }
    }
    out
}

fn handle(stream: &mut TcpStream, st: &Mutex<Store>, reg: &Arc<zte_timer::Registry>) {
    let Some((method, path, headers, body)) = read_req(stream) else { return };
    let path_only = path.split('?').next().unwrap_or(path.as_str());
    if method == "GET" && path_only == "/metrics" {
        let start = std::time::Instant::now();
        write_json(stream, 200, &reg.export());
        reg.observe("get.metrics", start.elapsed(), 200);
        return;
    }
    let actor = headers.get("x-zte-actor-key-id").map(|s| s.as_str()).unwrap_or("");
    let _g = zte_timer::Guard::start(Arc::clone(reg), &path, &method, actor);
    if method == "GET" && path == "/health" {
        let g = st.lock().unwrap();
        write_json(stream, 200, &json!({"ok":true,"service":"audit","runtime":"rust","reports":g.reports.len(),"rla_samples":g.samples.len()}));
        return;
    }
    if headers.get("content-type").map(|c| c.to_ascii_lowercase().contains("xml")).unwrap_or(false) {
        err(stream, 400, "xml_forbidden", "XML is not on the ZTE wire");
        return;
    }
    if method == "POST" && path.starts_with("/commands/") {
        command(stream, st, path.trim_start_matches("/commands/"), &body);
        return;
    }
    if method == "GET" && path.starts_with("/queries/") {
        let (name, qs) = path[9..].split_once('?').unwrap_or((&path[9..], ""));
        query(stream, st, name, qs);
        return;
    }
    err(stream, 404, "not_found", &path);
}

fn command(stream: &mut TcpStream, st: &Mutex<Store>, name: &str, body: &[u8]) {
    if ["HardDelete", "HardDeleteVoter", "PurgeVoter", "EraseVoter"].contains(&name) {
        err(stream, 400, "hard_delete_forbidden", "Hard erase is a bug. Soft-delete only.");
        return;
    }
    let env: Value = serde_json::from_slice(body).unwrap_or(json!({}));
    let b = env.get("body").cloned().unwrap_or(json!({}));
    let mut g = st.lock().unwrap();
    match name {
        "SubmitObserverReport" => {
            let precinct = s(b.get("precinct_id"));
            let party = s(b.get("party_id"));
            let text = s(b.get("text"));
            if precinct.trim().is_empty() || party.trim().is_empty() || text.trim().is_empty() {
                err(stream, 400, "missing_field", "body.precinct_id, party_id, and text required");
                return;
            }
            let rec = json!({"@type":"ZTE.ObserverReport","id":uuidv7(),"precinct_id":precinct,"party_id":party,"text":text,"submitted_at":utc_now()});
            g.reports.push(rec.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":rec}));
        }
        "DrawRLASample" => {
            let seed = s(b.get("seed"));
            let set_id = s(b.get("image_set_id"));
            let ids: Vec<String> = b.get("ids").and_then(|x| x.as_array()).map(|a| a.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect()).unwrap_or_default();
            let alpha = b.get("alpha").and_then(|x| x.as_f64());
            let margin = b.get("diluted_margin").and_then(|x| x.as_f64());
            let (Some(alpha), Some(margin)) = (alpha, margin) else {
                err(stream, 400, "missing_knob", "body.alpha and diluted_margin required");
                return;
            };
            if seed.trim().is_empty() || set_id.trim().is_empty() || ids.is_empty() {
                err(stream, 400, "missing_field", "body.seed, image_set_id, and ids required");
                return;
            }
            let unique = unique(&ids);
            let need = match comparison_n(alpha, margin, unique.len()) {
                Ok(n) => n,
                Err(e) => {
                    err(stream, 400, e, e);
                    return;
                }
            };
            let mut size = need;
            if let Some(n) = b.get("n") {
                let Some(n) = n.as_u64() else {
                    err(stream, 400, "bad_n", "body.n must be an integer");
                    return;
                };
                if n < 1 {
                    err(stream, 400, "bad_n", "bad_n");
                    return;
                }
                if (n as usize) < need {
                    err(stream, 400, "under_sample", "under_sample");
                    return;
                }
                size = (n as usize).min(unique.len());
            }
            let order: Vec<String> = permute_rla(&unique, &seed).into_iter().take(size).collect();
            if let Some(claimed) = b.get("order").and_then(|x| x.as_array()) {
                let claimed: Vec<String> = claimed.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect();
                if claimed != order {
                    let bias = g.biases.entry(set_id.clone()).or_insert_with(|| json!({"@type":"ZTE.RLASampleBias","image_set_id":set_id,"seed":seed,"detected_at":utc_now()})).clone();
                    write_json(stream, 409, &json!({"@type":"ZTE.Error","code":"biased_sample","message":"claimed order does not match public seed","body":bias}));
                    return;
                }
            }
            let rec = json!({
                "@type":"ZTE.RLASample","id":uuidv7(),"image_set_id":set_id,"seed":seed,
                "alpha":alpha,"diluted_margin":margin,"n":size,"order":order,
                "order_sha256":order_sha(&order),"as_of":utc_now()
            });
            let id = rec["id"].as_str().unwrap().to_string();
            g.samples.insert(id, rec.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":rec}));
        }
        "ExpandRLASample" => {
            let sid = s(b.get("id"));
            let extra = b.get("extra").and_then(|x| x.as_i64()).unwrap_or(0);
            if extra < 1 {
                err(stream, 400, "bad_n", "body.extra required");
                return;
            }
            let Some(rec) = g.samples.get(&sid).cloned() else {
                err(stream, 404, "unknown_sample", &sid);
                return;
            };
            let ids: Vec<String> = b.get("ids").and_then(|x| x.as_array()).map(|a| a.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect()).unwrap_or_default();
            if ids.is_empty() {
                err(stream, 400, "missing_field", "body.ids is the committed universe");
                return;
            }
            let unique = unique(&ids);
            let full = permute_rla(&unique, &s(rec.get("seed")));
            let have: Vec<String> = rec.get("order").and_then(|x| x.as_array()).map(|a| a.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect()).unwrap_or_default();
            let mut take = Vec::new();
            for x in full {
                if have.contains(&x) {
                    continue;
                }
                take.push(x);
                if take.len() >= extra as usize {
                    break;
                }
            }
            let mut order = have;
            order.extend(take);
            let mut out = rec;
            out["n"] = json!(order.len());
            out["order"] = json!(order);
            out["order_sha256"] = json!(order_sha(&order));
            out["expanded"] = json!(true);
            out["as_of"] = json!(utc_now());
            g.samples.insert(sid, out.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":out}));
        }
        "RecordRLAComparison" => {
            if b.get("cvr_wire").is_some() && !b.get("cvr_wire").unwrap().is_null() {
                err(stream, 400, "clerk_cvr_forbidden", "occupancy bits come from CounterAgreement, not the command body");
                return;
            }
            err(stream, 409, "no_agreed_occupancy", "need three matching occupancy reports");
        }
        _ => err(stream, 404, "unknown_command", &format!("no handler for {name}")),
    }
}

fn query(stream: &mut TcpStream, st: &Mutex<Store>, name: &str, qs: &str) {
    let mut q = HashMap::new();
    for part in qs.split('&') {
        if let Some((k, v)) = part.split_once('=') {
            q.insert(k.to_string(), v.to_string());
        }
    }
    let g = st.lock().unwrap();
    match name {
        "ObserverReportIndex" => {
            let mut counts: HashMap<(String, String), i64> = HashMap::new();
            for r in &g.reports {
                *counts.entry((s(r.get("precinct_id")), s(r.get("party_id")))).or_insert(0) += 1;
            }
            let mut rows: Vec<Value> = counts.into_iter().map(|((p, party), n)| json!({"precinct_id":p,"party_id":party,"count":n})).collect();
            rows.sort_by(|a, b| a["precinct_id"].as_str().cmp(&b["precinct_id"].as_str()));
            write_json(stream, 200, &json!({"body":{"@type":"ZTE.ObserverReportIndex","as_of":utc_now(),"rows":rows,"report_count":g.reports.len()}}));
        }
        "RLASample" => {
            let id = q.get("id").cloned().unwrap_or_default();
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is the sample or image_set_id");
                return;
            }
            if let Some(rec) = g.samples.get(&id) {
                write_json(stream, 200, &json!({"body":rec}));
                return;
            }
            for rec in g.samples.values() {
                if s(rec.get("image_set_id")) == id {
                    write_json(stream, 200, &json!({"body":rec}));
                    return;
                }
            }
            err(stream, 404, "unknown_sample", &id);
        }
        "RLASampleBias" => {
            let id = q.get("id").cloned().unwrap_or_default();
            match g.biases.get(&id) {
                Some(rec) => write_json(stream, 200, &json!({"body":rec})),
                None => err(stream, 404, "unknown_bias", &id),
            }
        }
        _ => err(stream, 404, "unknown_query", &format!("no handler for {name}")),
    }
}

fn main() {
    let listen = env::args().position(|a| a == "-listen").and_then(|i| env::args().nth(i + 1)).unwrap_or_else(|| "127.0.0.1:8003".into());
    let listener = TcpListener::bind(&listen).expect("bind");
    println!("READY {}", listener.local_addr().unwrap());
    let reg = Arc::new(zte_timer::Registry::new());
    let st = Arc::new(Mutex::new(Store { reports: vec![], samples: HashMap::new(), biases: HashMap::new() }));
    for stream in listener.incoming() {
        if let Ok(mut s) = stream {
            let st = st.clone();
            let reg = reg.clone();
            std::thread::spawn(move || handle(&mut s, &st, &reg));
        }
    }
}
