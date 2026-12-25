//! Scanning CQRS HTTP in Rust. Python is tests only.
mod fills;
mod marks;
use fills::{as_f, option_fills, option_rows, vote_for_map, vote_variation_map};
use marks::{close_contest_gallery, marginal_mark_queue};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::{HashMap, HashSet};
use std::env;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::time::{SystemTime, UNIX_EPOCH};

struct Store {
    objects: HashMap<String, Vec<u8>>,
    hopper: Vec<Vec<u8>>,
    captures: Vec<Value>,
    commitments: Vec<Value>,
    disagreements: Vec<Value>,
    strays: Vec<Value>,
    duplicates: Vec<Value>,
    bad_sigs: Vec<Value>,
    substitutions: Vec<Value>,
    check_ins: Vec<String>,
    issued: Vec<Value>,
    walkaways: Vec<String>,
    voids: Vec<Value>,
    provisionals: Vec<String>,
    mail_counted: Vec<String>,
    reconciliations: Vec<Value>,
    unused: i64,
    published: HashSet<String>,
    published_sets: HashMap<String, Value>,
    reviews: HashMap<String, Value>,
}

fn wire_fp(w: &Value) -> String {
    let bid = s(w.get("ballot_id"));
    let parts: Vec<String> = w
        .get("marks")
        .and_then(|m| m.as_array())
        .map(|arr| {
            arr.iter()
                .map(|m| format!("{}={}", s(m.get("option_id")), s(m.get("state"))))
                .collect()
        })
        .unwrap_or_default();
    format!("{bid}:{}", parts.join(","))
}

fn sheet_channel(row: &Value) -> String {
    let ch = s(row.get("channel"));
    if ch.is_empty() { "precinct".into() } else { ch }
}

fn live_precinct_u(g: &Store, pid: &str) -> String {
    let void_u: HashSet<String> = g
        .voids
        .iter()
        .map(|v| s(v.get("printed_code")))
        .filter(|u| !u.is_empty())
        .collect();
    for row in &g.issued {
        if s(row.get("person_id")) != pid || sheet_channel(row) != "precinct" {
            continue;
        }
        let u = s(row.get("printed_code"));
        if !u.is_empty() && !void_u.contains(&u) {
            return u;
        }
    }
    String::new()
}

fn find_issued(g: &Store, printed: &str) -> Option<Value> {
    g.issued.iter().find(|r| s(r.get("printed_code")) == printed).cloned()
}

fn mail_in_count(g: &Store, printed: &str) -> bool {
    if g.mail_counted.iter().any(|u| u == printed) {
        return true;
    }
    g.commitments.iter().any(|c| {
        let u = s(c.get("wire").and_then(|w| w.get("ballot_id")));
        let u = if u.is_empty() { s(c.get("pair_id")) } else { u };
        u == printed
    })
}

fn reconcile_absentee(g: &mut Store, pid: &str, mail_u: &str, precinct_u: &str) -> Result<Value, (u16, &'static str, String)> {
    let mail_row = find_issued(g, mail_u);
    let prec_row = find_issued(g, precinct_u);
    let Some(mail_row) = mail_row.filter(|r| sheet_channel(r) == "mail") else {
        return Err((404, "unknown_mail", "RecordMailReceived first".into()));
    };
    if s(mail_row.get("person_id")) != pid {
        return Err((409, "person_mismatch", "mail U is another person".into()));
    }
    let Some(prec_row) = prec_row.filter(|r| sheet_channel(r) == "precinct") else {
        return Err((404, "unknown_precinct", "RecordBallotIssued first".into()));
    };
    if s(prec_row.get("person_id")) != pid {
        return Err((409, "person_mismatch", "precinct U is another person".into()));
    }
    if mail_u == precinct_u {
        return Err((409, "same_u", "mail and precinct U must differ".into()));
    }
    if let Some(ex) = g.reconciliations.iter().find(|r| {
        s(r.get("person_id")) == pid && s(r.get("mail_u")) == mail_u && s(r.get("precinct_u")) == precinct_u
    }) {
        return Ok(ex.clone());
    }
    let rec = json!({
        "@type":"ZTE.AbsenteeReconciliation","person_id":pid,
        "mail_u":mail_u,"precinct_u":precinct_u,
        "night_included":mail_in_count(g, mail_u),"superseded_at":utc_now()
    });
    g.reconciliations.push(rec.clone());
    if !g.voids.iter().any(|v| s(v.get("printed_code")) == mail_u) {
        g.voids.push(json!({
            "@type":"ZTE.SheetVoid","printed_code":mail_u,
            "reason":"absentee_superseded","voided_at":s(rec.get("superseded_at"))
        }));
    }
    Ok(rec)
}

fn utc_now() -> String {
    let secs = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_secs();
    format!("1970-01-01T{:02}:{:02}:{:02}Z", (secs / 3600) % 24, (secs / 60) % 60, secs % 60)
}

fn sha_hex(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}

fn permute(items: &[Vec<u8>], seed: &str) -> Vec<Vec<u8>> {
    let mut out = items.to_vec();
    let n = out.len();
    for i in (1..n).rev() {
        let d = Sha256::digest(format!("{seed}:{i}").as_bytes());
        let j = u64::from_be_bytes(d[..8].try_into().unwrap()) as usize % (i + 1);
        out.swap(i, j);
    }
    out
}

fn write_http(stream: &mut TcpStream, status: u16, reason: &str, headers: &[(&str, String)], body: &[u8]) {
    zte_timer::set_status(status);
    let mut h = format!("HTTP/1.1 {status} {reason}\r\nContent-Length: {}\r\nConnection: close\r\n", body.len());
    for (k, v) in headers {
        h.push_str(&format!("{k}: {v}\r\n"));
    }
    h.push_str("\r\n");
    let _ = stream.write_all(h.as_bytes());
    let _ = stream.write_all(body);
}

fn write_json(stream: &mut TcpStream, status: u16, v: &Value, extra: &[(&str, String)]) {
    let body = v.to_string();
    let mut hs: Vec<(&str, String)> = vec![("Content-Type", "application/json".into())];
    hs.extend_from_slice(extra);
    let reason = match status {
        200 => "OK",
        400 => "Bad Request",
        404 => "Not Found",
        409 => "Conflict",
        _ => "Error",
    };
    write_http(stream, status, reason, &hs, body.as_bytes());
}

fn err(stream: &mut TcpStream, status: u16, code: &str, message: &str) {
    write_json(stream, status, &json!({"@type":"ZTE.Error","code":code,"message":message}), &[]);
}

fn s(v: Option<&Value>) -> String {
    v.and_then(|x| x.as_str()).unwrap_or("").to_string()
}

fn as_s(v: Option<&Value>, fallback: &str) -> String {
    match v {
        None => fallback.into(),
        Some(Value::Null) => fallback.into(),
        Some(Value::String(t)) => {
            let t = t.trim();
            if t.is_empty() {
                fallback.into()
            } else {
                t.into()
            }
        }
        Some(Value::Number(n)) => n.to_string(),
        Some(other) => {
            let t = other.to_string();
            if t == "null" {
                fallback.into()
            } else {
                t.trim_matches('"').into()
            }
        }
    }
}

fn marks_list(v: Option<&Value>) -> Vec<Value> {
    let mut out = Vec::new();
    let Some(arr) = v.and_then(|x| x.as_array()) else {
        return out;
    };
    for item in arr {
        let oid = as_s(item.get("option_id"), "");
        let st = as_s(item.get("state"), "");
        if oid.is_empty() || (st != "mark" && st != "no_mark") {
            continue;
        }
        out.push(json!({"option_id": oid, "state": st}));
    }
    out
}

fn marks_fp(marks: &[Value]) -> String {
    let mut parts: Vec<String> = marks
        .iter()
        .map(|m| format!("{}={}", as_s(m.get("option_id"), ""), as_s(m.get("state"), "")))
        .collect();
    parts.sort();
    parts.join(",")
}

fn changed_bits(original: &[Value], current: &[Value]) -> Vec<Value> {
    let mut orig = HashMap::new();
    for m in original {
        orig.insert(as_s(m.get("option_id"), ""), as_s(m.get("state"), ""));
    }
    let mut out = Vec::new();
    for m in current {
        let oid = as_s(m.get("option_id"), "");
        let st = as_s(m.get("state"), "");
        if let Some(prev) = orig.get(&oid) {
            if !oid.is_empty() && prev != &st {
                out.push(json!({"option_id": oid, "from": prev, "to": st}));
            }
        }
    }
    out
}

fn stamp_inventory(comm: &mut Value, b: &Value) {
    if let Some(obj) = comm.as_object_mut() {
        obj.insert(
            "container_id".into(),
            json!(as_s(b.get("container_id"), "unboxed")),
        );
        obj.insert(
            "device_id".into(),
            json!(as_s(b.get("device_id"), "lab-hopper")),
        );
        obj.insert("scan_pass".into(), json!(as_s(b.get("scan_pass"), "1")));
    }
}

fn printed_code_of(c: &Value) -> String {
    let u = as_s(c.get("wire").and_then(|w| w.get("ballot_id")), "");
    if !u.is_empty() {
        return u;
    }
    as_s(c.get("pair_id"), "")
}

fn card_inventory(commits: &[Value], container: &str) -> Value {
    #[derive(Eq, PartialEq, Ord, PartialOrd, Hash, Clone)]
    struct Key(String, String, String);
    let mut grouped: HashMap<Key, Value> = HashMap::new();
    for c in commits {
        let tote = as_s(c.get("container_id"), "unboxed");
        if !container.is_empty() && tote != container {
            continue;
        }
        let k = Key(
            tote.clone(),
            as_s(c.get("device_id"), "lab-hopper"),
            as_s(c.get("scan_pass"), "1"),
        );
        let boxv = grouped.entry(k.clone()).or_insert_with(|| {
            json!({
                "@type":"ZTE.CardBox","container_id":k.0,"device_id":k.1,"scan_pass":k.2,
                "sheet_count":0,"printed_codes":[],"pair_ids":[]
            })
        });
        let n = boxv.get("sheet_count").and_then(|x| x.as_i64()).unwrap_or(0) + 1;
        if let Some(obj) = boxv.as_object_mut() {
            obj.insert("sheet_count".into(), json!(n));
            let u = printed_code_of(c);
            let pair = as_s(c.get("pair_id"), &u);
            if !u.is_empty() {
                let mut codes = obj
                    .get("printed_codes")
                    .and_then(|x| x.as_array())
                    .cloned()
                    .unwrap_or_default();
                if !codes.iter().any(|x| as_s(Some(x), "") == u) {
                    codes.push(json!(u));
                }
                obj.insert("printed_codes".into(), json!(codes));
            }
            if !pair.is_empty() {
                let mut pairs = obj
                    .get("pair_ids")
                    .and_then(|x| x.as_array())
                    .cloned()
                    .unwrap_or_default();
                if !pairs.iter().any(|x| as_s(Some(x), "") == pair) {
                    pairs.push(json!(pair));
                }
                obj.insert("pair_ids".into(), json!(pairs));
            }
        }
    }
    let mut keys: Vec<Key> = grouped.keys().cloned().collect();
    keys.sort();
    let boxes: Vec<Value> = keys.into_iter().map(|k| grouped.remove(&k).unwrap()).collect();
    let sheet_count: i64 = boxes
        .iter()
        .map(|b| b.get("sheet_count").and_then(|x| x.as_i64()).unwrap_or(0))
        .sum();
    json!({
        "@type":"ZTE.CardInventory","boxes":boxes,"sheet_count":sheet_count,"box_count":boxes.len()
    })
}

fn wire_sha(wire: Option<&Value>) -> String {
    let bid = as_s(wire.and_then(|w| w.get("ballot_id")).or_else(|| wire.and_then(|w| w.get("id"))), "");
    let mut parts: Vec<String> = marks_list(wire.and_then(|w| w.get("marks")))
        .iter()
        .map(|m| format!("{}={}", as_s(m.get("option_id"), ""), as_s(m.get("state"), "")))
        .collect();
    parts.sort();
    let mut h = Sha256::new();
    h.update(format!("{}|{}", bid, parts.join(",")).as_bytes());
    format!("{:x}", h.finalize())
}

fn logic_and_accuracy(commits: &[Value]) -> Value {
    let mut sheets = Vec::new();
    let mut zero = true;
    let mut h = Sha256::new();
    for c in commits {
        let sha = wire_sha(c.get("wire"));
        for i in (0..sha.len()).step_by(2) {
            if i + 1 < sha.len() {
                if let Ok(b) = u8::from_str_radix(&sha[i..i + 2], 16) {
                    h.update([b]);
                }
            }
        }
        for m in marks_list(c.get("wire").and_then(|w| w.get("marks"))) {
            if as_s(m.get("state"), "") == "mark" {
                zero = false;
            }
        }
        sheets.push(json!({"printed_code": printed_code_of(c), "wire_sha256": sha}));
    }
    if sheets.is_empty() {
        zero = true;
    }
    let kind = if sheets.is_empty() || zero {
        "zero"
    } else {
        "test_deck"
    };
    json!({
        "@type":"ZTE.LogicAndAccuracyReport",
        "kind":kind,
        "zero":zero,
        "sheet_count":sheets.len(),
        "report_sha256":format!("{:x}", h.finalize()),
        "sheets":sheets
    })
}

fn ensure_review(
    reviews: &mut HashMap<String, Value>,
    printed: &str,
    wire: &Value,
    png: &[u8],
    book: &Value,
    vote_for: Option<&Value>,
    threshold: f64,
) {
    if printed.is_empty() || reviews.contains_key(printed) {
        return;
    }
    let mut th = threshold;
    if th <= 0.0 {
        th = 0.10;
    }
    reviews.insert(
        printed.into(),
        json!({
            "@type":"ZTE.BallotReview","printed_code":printed,
            "original_marks": marks_list(wire.get("marks")),
            "options": option_rows(book),
            "fills": option_fills(png, book),
            "mark_fill_threshold": th,
            "vote_for": vote_for_map(book, vote_for),
            "vote_variation": vote_variation_map(book),
            "interpretations":[],"contacts":[],
            "status":"open","changed_bits":[],"disagreement":null
        }),
    );
}

fn apply_interpretation(review: &mut Value, actor: &str, party: &str, marks: Vec<Value>, at: &str) -> Result<(), (u16, &'static str, &'static str)> {
    if actor.is_empty() {
        return Err((400, "missing_actor", "meta.actor_key_id required"));
    }
    if party.is_empty() {
        return Err((400, "missing_party", "body.party_id required (reviewer affiliation)"));
    }
    if marks.is_empty() {
        return Err((400, "missing_marks", "body.marks is the reviewer's occupancy"));
    }
    let orig = review
        .get("original_marks")
        .and_then(|x| x.as_array())
        .cloned()
        .unwrap_or_default();
    let bits = changed_bits(&orig, &marks);
    let row = json!({
        "actor_key_id":actor,"party_id":party,"marks":marks,"recorded_at":at,"changed_bits":bits
    });
    let mut proposed: Vec<Value> = review
        .get("interpretations")
        .and_then(|x| x.as_array())
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter(|r| as_s(r.get("actor_key_id"), "") != actor)
        .collect();
    proposed.push(row);
    let mut parties = HashSet::new();
    for r in &proposed {
        parties.insert(as_s(r.get("party_id"), ""));
    }
    if proposed.len() >= 2 && parties.len() < 2 {
        return Err((409, "same_party", "two-party boards need different party_id"));
    }
    if let Some(obj) = review.as_object_mut() {
        obj.insert("interpretations".into(), json!(proposed.clone()));
        if proposed.len() < 2 {
            obj.insert("status".into(), json!("open"));
            obj.insert("changed_bits".into(), json!(bits));
            obj.insert("disagreement".into(), Value::Null);
            return Ok(());
        }
        let mut fps = HashSet::new();
        for r in &proposed {
            let mm = r.get("marks").and_then(|x| x.as_array()).cloned().unwrap_or_default();
            fps.insert(marks_fp(&mm));
        }
        if fps.len() == 1 {
            let first = proposed[0]
                .get("marks")
                .and_then(|x| x.as_array())
                .cloned()
                .unwrap_or_default();
            obj.insert("status".into(), json!("agreed"));
            obj.insert("changed_bits".into(), json!(changed_bits(&orig, &first)));
            obj.insert("disagreement".into(), Value::Null);
            return Ok(());
        }
        let ids: Vec<String> = proposed.iter().map(|r| as_s(r.get("actor_key_id"), "")).collect();
        let ps: Vec<String> = proposed.iter().map(|r| as_s(r.get("party_id"), "")).collect();
        obj.insert("status".into(), json!("disagreed"));
        obj.insert("changed_bits".into(), json!([]));
        obj.insert(
            "disagreement".into(),
            json!({
                "@type":"ZTE.AdjudicationDisagreement",
                "printed_code": obj.get("printed_code").cloned().unwrap_or(json!("")),
                "actor_ids":ids,"party_ids":ps,
                "summary":"two-party occupancy split; no silent majority; paper stays",
                "detected_at":at
            }),
        );
    }
    Ok(())
}

fn adjudication_log(reviews: &HashMap<String, Value>, printed: &str) -> Value {
    let mut keys: Vec<String> = reviews.keys().cloned().collect();
    keys.sort();
    let mut entries = Vec::new();
    for k in keys {
        if !printed.is_empty() && k != printed {
            continue;
        }
        let rec = &reviews[&k];
        let inter = rec.get("interpretations").and_then(|x| x.as_array()).cloned().unwrap_or_default();
        let orig = rec.get("original_marks").and_then(|x| x.as_array()).cloned().unwrap_or_default();
        if inter.is_empty() {
            continue;
        }
        let readers: Vec<Value> = inter
            .iter()
            .map(|r| {
                let mm = r.get("marks").and_then(|x| x.as_array()).cloned().unwrap_or_default();
                let bits = r
                    .get("changed_bits")
                    .and_then(|x| x.as_array())
                    .cloned()
                    .unwrap_or_else(|| changed_bits(&orig, &mm));
                json!({
                    "actor_key_id": r.get("actor_key_id"),
                    "party_id": r.get("party_id"),
                    "marks": mm,
                    "changed_bits": bits,
                    "recorded_at": r.get("recorded_at")
                })
            })
            .collect();
        entries.push(json!({
            "@type":"ZTE.AdjudicationLogEntry",
            "printed_code": rec.get("printed_code"),
            "original_marks": orig,
            "interpretations": readers,
            "changed_bits": rec.get("changed_bits").cloned().unwrap_or(json!([])),
            "status": as_s(rec.get("status"), "open"),
            "disagreement": rec.get("disagreement")
        }));
    }
    json!({"@type":"ZTE.AdjudicationLog","entries":entries,"sheet_count":entries.len()})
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
        if buf.len() > 16_000_000 {
            return None;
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

fn handle(stream: &mut TcpStream, st: &Mutex<Store>, reg: &Arc<zte_timer::Registry>) {
    let Some((method, path, headers, body)) = read_req(stream) else { return };
    let path_only = path.split('?').next().unwrap_or(path.as_str());
    if method == "GET" && path_only == "/metrics" {
        let start = std::time::Instant::now();
        write_json(
            stream,
            200,
            &reg.export(),
            &[("Cache-Control", "no-store".into())],
        );
        reg.observe("get.metrics", start.elapsed(), 200);
        return;
    }
    let actor = headers.get("x-zte-actor-key-id").map(|s| s.as_str()).unwrap_or("");
    let _g = zte_timer::Guard::start(Arc::clone(reg), &path, &method, actor);
    if method == "GET" && path == "/health" {
        let g = st.lock().unwrap();
        write_json(
            stream,
            200,
            &json!({"ok":true,"service":"capture","runtime":"rust","imaging":"lab-hopper","hopper_remaining":g.hopper.len(),"captures":g.captures.len()}),
            &[],
        );
        return;
    }
    if headers.get("content-type").map(|c| c.to_ascii_lowercase().contains("xml")).unwrap_or(false) {
        err(stream, 400, "xml_forbidden", "XML is not on the ZTE wire");
        return;
    }
    if method == "PUT" && path == "/objects" {
        if body.len() < 4 || &body[..4] != b"\x89PNG" {
            err(stream, 400, "not_png", "object store ingest is PNG");
            return;
        }
        let dig = sha_hex(&body);
        st.lock().unwrap().objects.insert(dig.clone(), body);
        write_json(stream, 200, &json!({"object_store_id":dig,"png_sha256":dig}), &[]);
        return;
    }
    if method == "GET" && path.starts_with("/public/objects/") {
        let sha = path.trim_start_matches("/public/objects/");
        let g = st.lock().unwrap();
        if !g.published.contains(sha) {
            err(stream, 404, "not_public", sha);
            return;
        }
        match g.objects.get(sha) {
            Some(data) => write_http(
                stream,
                200,
                "OK",
                &[("Content-Type", "image/png".into())],
                data,
            ),
            None => err(stream, 404, "missing_object", sha),
        }
        return;
    }
    if method == "GET" && path.starts_with("/objects/") {
        let sha = path.trim_start_matches("/objects/");
        let g = st.lock().unwrap();
        match g.objects.get(sha) {
            Some(data) => write_http(
                stream,
                200,
                "OK",
                &[("Content-Type", "image/png".into())],
                data,
            ),
            None => err(stream, 404, "missing_object", sha),
        }
        return;
    }
    if method == "POST" && path.starts_with("/commands/") {
        command(stream, st, path.trim_start_matches("/commands/"), &body);
        return;
    }
    if method == "GET" && path.starts_with("/queries/") {
        let rest = &path[9..];
        let (name, qs) = rest.split_once('?').unwrap_or((rest, ""));
        query(stream, st, name, qs);
        return;
    }
    err(stream, 404, "not_found", &path);
}

fn contains(v: &[String], id: &str) -> bool {
    v.iter().any(|x| x == id)
}

fn command(stream: &mut TcpStream, st: &Mutex<Store>, name: &str, body: &[u8]) {
    if ["HardDelete", "HardDeleteVoter", "PurgeVoter", "EraseVoter"].contains(&name) {
        err(stream, 400, "hard_delete_forbidden", "Hard erase is a bug. Soft-delete only.");
        return;
    }
    let env: Value = serde_json::from_slice(body).unwrap_or(json!({}));
    let b = env.get("body").cloned().unwrap_or(json!({}));
    let actor = as_s(env.get("meta").and_then(|m| m.get("actor_key_id")), "");
    let mut g = st.lock().unwrap();
    match name {
        "LoadLabHopper" => {
            let mut blobs = Vec::new();
            if let Some(arr) = b.get("png_sha256s").and_then(|x| x.as_array()) {
                for d in arr {
                    let key = s(Some(d));
                    match g.objects.get(&key) {
                        Some(bytes) => blobs.push(bytes.clone()),
                        None => {
                            err(stream, 404, "missing_object", &key);
                            return;
                        }
                    }
                }
            }
            let n = blobs.len();
            g.hopper = blobs;
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","count":n}), &[]);
        }
        "ShuffleLabHopper" => {
            let seed = s(b.get("seed"));
            if seed.trim().is_empty() {
                err(stream, 400, "missing_seed", "body.seed required");
                return;
            }
            if let Some(arr) = b.get("png_sha256s").and_then(|x| x.as_array()) {
                if !arr.is_empty() {
                    let mut blobs = Vec::new();
                    for d in arr {
                        let key = s(Some(d));
                        match g.objects.get(&key) {
                            Some(bytes) => blobs.push(bytes.clone()),
                            None => {
                                err(stream, 404, "missing_object", &key);
                                return;
                            }
                        }
                    }
                    g.hopper = blobs;
                }
            }
            g.hopper = permute(&g.hopper, &seed);
            let order: Vec<String> = g.hopper.iter().map(|p| sha_hex(p)).collect();
            let n = order.len();
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","seed":seed,"order":order,"count":n}), &[]);
        }
        "ScanNext" => {
            let role = {
                let r = s(b.get("scanner_role"));
                if r.is_empty() { "a".into() } else { r }
            };
            let source = {
                let x = s(b.get("source"));
                if x.is_empty() { "lab".into() } else { x }
            };
            if source != "lab" {
                err(stream, 409, &format!("no_{source}"), "native capture HTTP is the lab hopper");
                return;
            }
            if g.hopper.is_empty() {
                err(stream, 409, "hopper_empty", "lab hopper is empty");
                return;
            }
            let png = g.hopper.remove(0);
            let dig = sha_hex(&png);
            g.objects.insert(dig.clone(), png);
            let cap = json!({
                "@type":"ZTE.ImageCapture","device_id":"lab-hopper","captured_at":utc_now(),
                "png_sha256":dig,"object_store_id":dig,"content_type":"image/png",
                "pair_id":"lab-pair","scanner_role":role
            });
            g.captures.push(cap.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":cap}), &[]);
        }
        "RecordImageCapture" => {
            let digest = s(b.get("png_sha256"));
            if digest.is_empty() {
                err(stream, 400, "missing_png", "body.png_sha256 required");
                return;
            }
            let Some(png) = g.objects.get(&digest).cloned() else {
                err(stream, 404, "missing_object", &digest);
                return;
            };
            if sha_hex(&png) != digest {
                err(stream, 409, "hash_mismatch", "bytes do not match png_sha256");
                return;
            }
            let cap = json!({
                "@type":"ZTE.ImageCapture",
                "device_id": if s(b.get("device_id")).is_empty() { "manual".into() } else { s(b.get("device_id")) },
                "captured_at": if s(b.get("captured_at")).is_empty() { utc_now() } else { s(b.get("captured_at")) },
                "png_sha256":digest,"object_store_id":digest,"content_type":"image/png",
                "pair_id": if s(b.get("pair_id")).is_empty() { "manual".into() } else { s(b.get("pair_id")) },
                "scanner_role": if s(b.get("scanner_role")).is_empty() { "a".into() } else { s(b.get("scanner_role")) }
            });
            g.captures.push(cap.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":cap}), &[]);
        }
        "RecordCheckIn" => {
            let pid = s(b.get("person_id"));
            if pid.trim().is_empty() {
                err(stream, 400, "missing_person", "body.person_id required");
                return;
            }
            if contains(&g.check_ins, &pid) {
                err(stream, 409, "duplicate_checkin", "person already checked in");
                return;
            }
            g.check_ins.push(pid.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","person_id":pid}), &[]);
        }
        "RecordBallotIssued" => {
            let pid = s(b.get("person_id"));
            let printed = s(b.get("printed_code"));
            if pid.trim().is_empty() || printed.trim().is_empty() {
                err(stream, 400, "missing_field", "person_id and printed_code required");
                return;
            }
            if !contains(&g.check_ins, &pid) {
                err(stream, 409, "not_checked_in", "RecordCheckIn first");
                return;
            }
            if g.issued.iter().any(|r| s(r.get("printed_code")) == printed) {
                err(stream, 409, "duplicate_u", "that U was already issued");
                return;
            }
            let rec = json!({"@type":"ZTE.BallotIssued","person_id":pid,"printed_code":printed,"channel":"precinct","issued_at":utc_now()});
            g.issued.push(rec.clone());
            let mail_us: Vec<String> = g
                .issued
                .iter()
                .filter(|row| s(row.get("person_id")) == pid && sheet_channel(row) == "mail")
                .map(|row| s(row.get("printed_code")))
                .filter(|u| !u.is_empty())
                .collect();
            for mail_u in mail_us {
                let _ = reconcile_absentee(&mut g, &pid, &mail_u, &printed);
            }
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":rec}), &[]);
        }
        "RecordMailReceived" => {
            let pid = s(b.get("person_id"));
            let printed = s(b.get("printed_code"));
            if pid.trim().is_empty() || printed.trim().is_empty() {
                err(stream, 400, "missing_field", "person_id and printed_code required");
                return;
            }
            if !live_precinct_u(&g, &pid).is_empty() {
                err(stream, 409, "already_voted_in_person", "in-person overrides mail");
                return;
            }
            if g.issued.iter().any(|r| s(r.get("printed_code")) == printed) {
                err(stream, 409, "duplicate_u", "that U was already issued");
                return;
            }
            let rec = json!({"@type":"ZTE.BallotIssued","person_id":pid,"printed_code":printed,"channel":"mail","issued_at":utc_now()});
            g.issued.push(rec.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":rec}), &[]);
        }
        "RecordMailCounted" => {
            let printed = s(b.get("printed_code"));
            if printed.trim().is_empty() {
                err(stream, 400, "missing_u", "body.printed_code required");
                return;
            }
            let Some(row) = find_issued(&g, &printed).filter(|r| sheet_channel(r) == "mail") else {
                err(stream, 404, "unknown_sheet", "RecordMailReceived first");
                return;
            };
            let pid = s(row.get("person_id"));
            if !live_precinct_u(&g, &pid).is_empty() {
                err(stream, 409, "already_voted_in_person", "in-person overrides mail");
                return;
            }
            if g.voids.iter().any(|v| s(v.get("printed_code")) == printed) {
                err(stream, 409, "already_superseded", "mail U was superseded");
                return;
            }
            if !g.mail_counted.iter().any(|u| u == &printed) {
                g.mail_counted.push(printed.clone());
            }
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","printed_code":printed,"person_id":pid}), &[]);
        }
        "ReconcileAbsentee" => {
            let pid = s(b.get("person_id"));
            let mail_u = s(b.get("mail_u"));
            let precinct_u = s(b.get("precinct_u"));
            if pid.trim().is_empty() || mail_u.trim().is_empty() || precinct_u.trim().is_empty() {
                err(stream, 400, "missing_field", "person_id, mail_u, and precinct_u required");
                return;
            }
            match reconcile_absentee(&mut g, &pid, &mail_u, &precinct_u) {
                Ok(rec) => write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":rec}), &[]),
                Err((st, code, msg)) => err(stream, st, code, &msg),
            }
        }
        "RecordWalkaway" => {
            let pid = s(b.get("person_id"));
            if pid.trim().is_empty() {
                err(stream, 400, "missing_person", "body.person_id required");
                return;
            }
            if !contains(&g.check_ins, &pid) {
                err(stream, 409, "not_checked_in", "RecordCheckIn first");
                return;
            }
            if !contains(&g.walkaways, &pid) {
                g.walkaways.push(pid.clone());
            }
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","person_id":pid}), &[]);
        }
        "RecordSheetVoid" => {
            let printed = s(b.get("printed_code"));
            let reason = s(b.get("reason"));
            if printed.trim().is_empty() {
                err(stream, 400, "missing_u", "body.printed_code required");
                return;
            }
            if !["spoil", "void", "fleeing", "absentee_superseded"].contains(&reason.as_str()) {
                err(stream, 400, "bad_reason", "reason is spoil, void, fleeing, or absentee_superseded");
                return;
            }
            if !g.issued.iter().any(|r| s(r.get("printed_code")) == printed) {
                err(stream, 404, "unknown_sheet", "RecordBallotIssued first");
                return;
            }
            let rec = json!({"@type":"ZTE.SheetVoid","printed_code":printed,"reason":reason,"voided_at":utc_now()});
            g.voids.push(rec.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":rec}), &[]);
        }
        "RecordProvisionalHeld" => {
            let pid = s(b.get("person_id"));
            if pid.trim().is_empty() {
                err(stream, 400, "missing_person", "body.person_id required");
                return;
            }
            if !contains(&g.check_ins, &pid) {
                err(stream, 409, "not_checked_in", "RecordCheckIn first");
                return;
            }
            if !contains(&g.provisionals, &pid) {
                g.provisionals.push(pid.clone());
            }
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","person_id":pid}), &[]);
        }
        "RecordUnusedStock" => {
            let n = b.get("count").and_then(|x| x.as_i64());
            let Some(n) = n else {
                err(stream, 400, "bad_count", "body.count required");
                return;
            };
            if n < 0 {
                err(stream, 400, "bad_count", "unused stock cannot be negative");
                return;
            }
            g.unused = n;
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","count":n}), &[]);
        }
        "RecordImageSubstitution" => {
            let orig = s(b.get("original_png_sha256"));
            let cleaned = s(b.get("cleaned_png_sha256"));
            if orig.trim().is_empty() || cleaned.trim().is_empty() {
                err(stream, 400, "missing_png", "body.original_png_sha256 and cleaned_png_sha256 required");
                return;
            }
            if !g.objects.contains_key(&orig) {
                err(stream, 404, "missing_object", &orig);
                return;
            }
            if !g.objects.contains_key(&cleaned) {
                err(stream, 404, "missing_object", &cleaned);
                return;
            }
            if let Some(ex) = g.substitutions.iter().find(|x| s(x.get("original_png_sha256")) == orig && s(x.get("cleaned_png_sha256")) == cleaned) {
                write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":ex}), &[]);
                return;
            }
            let rec = json!({
                "@type":"ZTE.ImageSubstitution","original_png_sha256":orig,"cleaned_png_sha256":cleaned,
                "substituted_at":utc_now(),"note":"Original is never deleted; public sees cleaned only."
            });
            g.substitutions.push(rec.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":rec}), &[]);
        }
        "CommitImagePair" => {
            let sha_a = s(b.get("png_sha256_a"));
            let sha_b = s(b.get("png_sha256_b"));
            if sha_a.is_empty() || sha_b.is_empty() {
                err(stream, 400, "missing_png", "body.png_sha256_a and png_sha256_b required");
                return;
            }
            if !b.get("book").map(|x| x.is_object()).unwrap_or(false) {
                err(stream, 400, "missing_book", "body.book (ZTE.BallotBook) required");
                return;
            }
            if !g.objects.contains_key(&sha_a) {
                err(stream, 404, "missing_object", &sha_a);
                return;
            }
            if !g.objects.contains_key(&sha_b) {
                err(stream, 404, "missing_object", &sha_b);
                return;
            }
            let Some(wa) = b.get("wire_a").filter(|x| x.is_object()) else {
                err(stream, 400, "missing_wires", "native capture HTTP compares wire_a and wire_b");
                return;
            };
            let Some(wb) = b.get("wire_b").filter(|x| x.is_object()) else {
                err(stream, 400, "missing_wires", "native capture HTTP compares wire_a and wire_b");
                return;
            };
            let pair_id = {
                let p = s(b.get("pair_id"));
                if p.is_empty() { sha_a.clone() } else { p }
            };
            if wire_fp(wa) != wire_fp(wb) {
                let rec = json!({
                    "@type":"ZTE.ScanDisagreement","pair_id":pair_id,
                    "png_sha256_a":sha_a,"png_sha256_b":sha_b,"detected_at":utc_now()
                });
                g.disagreements.push(rec.clone());
                write_json(
                    stream,
                    409,
                    &json!({"@type":"ZTE.Error","code":"scan_disagreement","message":"cameras disagree","body":rec}),
                    &[],
                );
                return;
            }
            let mut comm = json!({
                "@type":"ZTE.ImageCommitment","pair_id":pair_id,"png_sha256":sha_a,
                "png_sha256_a":sha_a,"png_sha256_b":sha_b,"committed_at":utc_now(),"wire":wa
            });
            stamp_inventory(&mut comm, &b);
            g.commitments.push(comm.clone());
            let mut u = printed_code_of(&comm);
            if u.is_empty() {
                u = pair_id.clone();
            }
            let png = g.objects.get(&sha_a).cloned().unwrap_or_default();
            let th = as_f(b.get("mark_fill_threshold"), 0.10);
            let book = b.get("book").cloned().unwrap_or(json!({}));
            ensure_review(&mut g.reviews, &u, wa, &png, &book, b.get("vote_for"), th);
            g.substitutions.push(json!({
                "@type":"ZTE.ImageSubstitution","original_png_sha256":sha_a,"cleaned_png_sha256":sha_a,
                "substituted_at":utc_now(),"note":"Original is never deleted; public sees cleaned only."
            }));
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":comm}), &[]);
        }
        "RecordBallotInterpretation" => {
            let printed = as_s(b.get("printed_code"), "");
            if printed.is_empty() {
                err(stream, 400, "missing_u", "body.printed_code required");
                return;
            }
            if !g.reviews.contains_key(&printed) {
                err(stream, 404, "unknown_sheet", "CommitImagePair first");
                return;
            }
            let mut actor = actor;
            if actor.is_empty() {
                actor = as_s(b.get("actor_key_id"), "");
            }
            let marks = marks_list(b.get("marks"));
            let at = utc_now();
            let rec = g.reviews.get_mut(&printed).unwrap();
            match apply_interpretation(rec, &actor, &as_s(b.get("party_id"), ""), marks, &at) {
                Ok(()) => {
                    let body = rec.clone();
                    write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":body}), &[]);
                }
                Err((status, code, msg)) => err(stream, status, code, msg),
            }
        }
        "PublishImages" => {
            let mut set_id = s(b.get("image_set_id"));
            if set_id.trim().is_empty() {
                set_id = utc_now();
            }
            if g.commitments.is_empty() {
                err(stream, 409, "nothing_to_publish", "CommitImagePair first");
                return;
            }
            let mut sheets = Vec::new();
            let mut cleaned_ids = Vec::new();
            for c in &g.commitments {
                let orig = s(c.get("png_sha256"));
                let sub = g.substitutions.iter().rev().find(|x| s(x.get("original_png_sha256")) == orig);
                let Some(sub) = sub else {
                    err(stream, 409, "missing_substitution", "every commitment needs a canonical substitution");
                    return;
                };
                let cleaned = s(sub.get("cleaned_png_sha256"));
                cleaned_ids.push(cleaned.clone());
                sheets.push(json!({
                    "pair_id":c.get("pair_id"),"cleaned_png_sha256":cleaned,
                    "original_png_sha256":orig,"committed_at":c.get("committed_at")
                }));
            }
            for cleaned in cleaned_ids {
                g.published.insert(cleaned);
            }
            let doc = json!({
                "@type":"ZTE.PublishedImageSet","as_of":utc_now(),"image_set_id":set_id,"sheets":sheets
            });
            g.published_sets.insert(set_id, doc.clone());
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":doc}), &[]);
        }
        _ => err(stream, 404, "unknown_command", &format!("no handler for {name}")),
    }
}

fn qmap(qs: &str) -> HashMap<String, String> {
    let mut m = HashMap::new();
    for part in qs.split('&') {
        if let Some((k, v)) = part.split_once('=') {
            m.insert(k.to_string(), v.to_string());
        }
    }
    m
}

fn last_event(stream: &mut TcpStream, rows: &[Value], id: &str, missing: &str) {
    if rows.is_empty() {
        err(stream, 404, missing, if id.is_empty() { "none" } else { id });
        return;
    }
    if id.is_empty() {
        write_json(stream, 200, &json!({"body": rows.last()}), &[("Cache-Control", "no-store".into())]);
        return;
    }
    if let Some(rec) = rows.iter().rev().find(|r| {
        s(r.get("pair_id")) == id
            || s(r.get("id")) == id
            || s(r.get("original_png_sha256")) == id
    }) {
        write_json(stream, 200, &json!({"body": rec}), &[("Cache-Control", "no-store".into())]);
    } else {
        err(stream, 404, missing, id);
    }
}

fn query(stream: &mut TcpStream, st: &Mutex<Store>, name: &str, qs: &str) {
    let q = qmap(qs);
    let g = st.lock().unwrap();
    match name {
        "ListCaptures" => write_json(
            stream,
            200,
            &json!({"body":{"@type":"ZTE.CaptureList","captures":g.captures}}),
            &[("Cache-Control", "no-store".into())],
        ),
        "ScannerCapabilities" => write_json(
            stream,
            200,
            &json!({"body":{"@type":"ZTE.ScannerCapabilities","device_id":"lab-hopper","make_and_model":"lab-hopper","document_formats":["image/png"],"input_sources":["Lab"],"x_resolutions":[300],"has_totals":false}}),
            &[("Cache-Control", "no-store".into())],
        ),
        "ImageSet" => write_json(
            stream,
            200,
            &json!({"body":{"@type":"ZTE.ImageSet","commitments":g.commitments,"disagreements":g.disagreements,"stray_marks":g.strays,"duplicate_sheets":g.duplicates,"bad_signatures":g.bad_sigs,"substitutions":g.substitutions}}),
            &[("Cache-Control", "no-store".into())],
        ),
        "AbsenteeReconciliation" => {
            let id = q.get("id").cloned().unwrap_or_default();
            if id.is_empty() {
                write_json(
                    stream,
                    200,
                    &json!({"body":{"@type":"ZTE.AbsenteeReconciliationList","reconciliations":g.reconciliations}}),
                    &[("Cache-Control", "no-store".into())],
                );
            } else if let Some(rec) = g.reconciliations.iter().rev().find(|r| {
                s(r.get("person_id")) == id || s(r.get("mail_u")) == id || s(r.get("precinct_u")) == id
            }) {
                write_json(stream, 200, &json!({"body": rec}), &[("Cache-Control", "no-store".into())]);
            } else {
                err(stream, 404, "unknown_reconciliation", &id);
            }
        }
        "CardInventory" => {
            let id = q.get("id").cloned().unwrap_or_default();
            write_json(
                stream,
                200,
                &json!({"body": card_inventory(&g.commitments, id.trim())}),
                &[("Cache-Control", "no-store".into())],
            );
        }
        "MarginalMarkQueue" => write_json(
            stream,
            200,
            &json!({"body": marginal_mark_queue(&g.reviews, 0.05)}),
            &[("Cache-Control", "no-store".into())],
        ),
        "CloseContestGallery" => write_json(
            stream,
            200,
            &json!({"body": close_contest_gallery(&g.reviews, q.get("id").map(|s| s.as_str()).unwrap_or(""), 0.05)}),
            &[("Cache-Control", "no-store".into())],
        ),
        "LogicAndAccuracy" => write_json(
            stream,
            200,
            &json!({"body": logic_and_accuracy(&g.commitments)}),
            &[("Cache-Control", "no-store".into())],
        ),
        "AdjudicationLog" => {
            let id = q.get("id").cloned().unwrap_or_default();
            write_json(
                stream,
                200,
                &json!({"body": adjudication_log(&g.reviews, id.trim())}),
                &[("Cache-Control", "no-store".into())],
            );
        }
        "PrecinctClose" => {
            write_json(
                stream,
                200,
                &json!({"body":{"@type":"ZTE.PrecinctClose","BallotCounts":[{"@type":"ElectionResults.BallotCounts","GpUnitId":"precinct","Type":"total","BallotsCast":0},{"@type":"ElectionResults.BallotCounts","GpUnitId":"precinct","Type":"election-day","BallotsCast":0},{"@type":"ElectionResults.BallotCounts","GpUnitId":"precinct","Type":"absentee-mail","BallotsOutstanding":0},{"@type":"ElectionResults.BallotCounts","GpUnitId":"precinct","Type":"provisional","BallotsCast":g.provisionals.len()}],"people":{"checked_in":g.check_ins.len(),"successful_votes":0,"walkaway":g.walkaways.len(),"void_unreplaced":0,"provisional_held":g.provisionals.len(),"logged_nonvotes":g.walkaways.len()+g.provisionals.len(),"remainder":g.check_ins.len() as i64 - g.walkaways.len() as i64 - g.provisionals.len() as i64,"balanced": (g.check_ins.len() as i64 - g.walkaways.len() as i64 - g.provisionals.len() as i64)==0},"sheets":{"supplied":g.issued.len(),"cast_counted":0,"spoiled_or_voided":g.voids.len(),"provisional_held":g.provisionals.len(),"unused":g.unused,"stuffing_extra":0,"remainder":g.issued.len() as i64 - g.voids.len() as i64 - g.provisionals.len() as i64 - g.unused,"balanced": (g.issued.len() as i64 - g.voids.len() as i64 - g.provisionals.len() as i64 - g.unused)==0}}}),
                &[("Cache-Control", "no-store".into())],
            );
        }
        "PublishedImageSet" => {
            let id = q.get("id").cloned().unwrap_or_default();
            if id.is_empty() {
                if let Some(v) = g.published_sets.values().next() {
                    write_json(stream, 200, &json!({"body": v}), &[("Cache-Control", "no-store".into())]);
                    return;
                }
                err(stream, 404, "unknown_set", "none");
                return;
            }
            match g.published_sets.get(&id) {
                Some(v) => write_json(stream, 200, &json!({"body": v}), &[("Cache-Control", "no-store".into())]),
                None => err(stream, 404, "unknown_set", &id),
            }
        }
        "ScanDisagreement" => last_event(stream, &g.disagreements, &q.get("id").cloned().unwrap_or_default(), "unknown_disagreement"),
        "StrayMarkEvent" => last_event(stream, &g.strays, &q.get("id").cloned().unwrap_or_default(), "unknown_stray"),
        "DuplicateSheetEvent" => last_event(stream, &g.duplicates, &q.get("id").cloned().unwrap_or_default(), "unknown_duplicate_sheet"),
        "BadSheetSignature" => last_event(stream, &g.bad_sigs, &q.get("id").cloned().unwrap_or_default(), "unknown_bad_signature"),
        "ImageSubstitution" => last_event(stream, &g.substitutions, &q.get("id").cloned().unwrap_or_default(), "unknown_substitution"),
        _ => err(stream, 404, "unknown_query", &format!("no handler for {name}")),
    }
}

fn main() {
    let listen = env::args()
        .position(|a| a == "-listen")
        .and_then(|i| env::args().nth(i + 1))
        .unwrap_or_else(|| "127.0.0.1:8001".into());
    let listener = TcpListener::bind(&listen).expect("bind");
    println!("READY {}", listener.local_addr().unwrap());
    let reg = Arc::new(zte_timer::Registry::new());
    let st = Arc::new(Mutex::new(Store {
        objects: HashMap::new(),
        hopper: Vec::new(),
        captures: Vec::new(),
        commitments: Vec::new(),
        disagreements: Vec::new(),
        strays: Vec::new(),
        duplicates: Vec::new(),
        bad_sigs: Vec::new(),
        substitutions: Vec::new(),
        check_ins: Vec::new(),
        issued: Vec::new(),
        walkaways: Vec::new(),
        voids: Vec::new(),
        provisionals: Vec::new(),
        mail_counted: Vec::new(),
        reconciliations: Vec::new(),
        unused: 0,
        published: HashSet::new(),
        published_sets: HashMap::new(),
        reviews: HashMap::new(),
    }));
    for stream in listener.incoming() {
        if let Ok(mut s) = stream {
            let st = st.clone();
            let reg = reg.clone();
            std::thread::spawn(move || handle(&mut s, &st, &reg));
        }
    }
}
