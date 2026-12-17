//! Counting CQRS HTTP in Rust. Python is tests only.
use base64::Engine;
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::env;
use std::io::{Cursor, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::time::{SystemTime, UNIX_EPOCH};

#[derive(Clone)]
struct Report {
    counter_id: String,
    image_set_id: String,
    wires: Option<Value>,
    cvr: String,
    err_hash: String,
    log: String,
    completed_at: String,
}

struct Store {
    reports: HashMap<String, Vec<Report>>,
    agreements: HashMap<String, Value>,
    disagreements: HashMap<String, Value>,
    wires: HashMap<String, Value>,
    disagreed: HashMap<String, bool>,
    shuffles: HashMap<String, Value>,
    mulligans: Vec<Value>,
    writein_crops: HashMap<String, Value>,
    writein_png: HashMap<String, Vec<u8>>,
    writein_marks: HashMap<String, Value>,
    writein_dis: HashMap<String, Value>,
    tampers: HashMap<String, Value>,
}

fn utc_now() -> String {
    let t = SystemTime::now().duration_since(UNIX_EPOCH).unwrap();
    let secs = t.as_secs();
    format!(
        "{:04}-{:02}-{:02}T{:02}:{:02}:{:02}Z",
        1970 + secs / 31536000,
        1,
        1,
        (secs / 3600) % 24,
        (secs / 60) % 60,
        secs % 60
    )
}

fn uuidv7() -> String {
    let ms = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_millis() as u64;
    format!(
        "0190{:012x}{:016x}",
        ms & 0xffffffffffff,
        ms.wrapping_mul(7919)
    )
}

fn sha_hex(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}

fn s(v: Option<&Value>) -> String {
    v.and_then(|x| x.as_str()).unwrap_or("").to_string()
}

fn as_i(v: Option<&Value>) -> i64 {
    match v {
        Some(Value::Number(n)) => n.as_i64().or_else(|| n.as_f64().map(|f| f as i64)).unwrap_or(0),
        Some(Value::String(t)) => t.parse().unwrap_or(0),
        _ => 0,
    }
}

fn write_http(stream: &mut TcpStream, status: u16, reason: &str, headers: &[(&str, String)], body: &[u8]) {
    zte_timer::set_status(status);
    let mut h = format!(
        "HTTP/1.1 {status} {reason}\r\nContent-Length: {}\r\nConnection: close\r\n",
        body.len()
    );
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
    write_json(
        stream,
        status,
        &json!({"@type":"ZTE.Error","code":code,"message":message}),
        &[],
    );
}

fn err_body(stream: &mut TcpStream, status: u16, code: &str, message: &str, extra: Value) {
    let mut m = Map::new();
    m.insert("@type".into(), json!("ZTE.Error"));
    m.insert("code".into(), json!(code));
    m.insert("message".into(), json!(message));
    if let Value::Object(o) = extra {
        for (k, v) in o {
            m.insert(k, v);
        }
    }
    write_json(stream, status, &Value::Object(m), &[]);
}

fn cache() -> Vec<(&'static str, String)> {
    vec![("Cache-Control", "no-store".into())]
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
    let want = headers
        .get("content-length")
        .and_then(|x| x.parse::<usize>().ok())
        .unwrap_or(0);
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

fn url_decode(raw: &str) -> String {
    let b = raw.as_bytes();
    let mut out = Vec::with_capacity(b.len());
    let mut i = 0;
    while i < b.len() {
        if b[i] == b'%' && i + 2 < b.len() {
            if let Ok(v) = u8::from_str_radix(&raw[i + 1..i + 3], 16) {
                out.push(v);
                i += 3;
                continue;
            }
        }
        out.push(if b[i] == b'+' { b' ' } else { b[i] });
        i += 1;
    }
    String::from_utf8_lossy(&out).into_owned()
}

fn qmap(qs: &str) -> HashMap<String, String> {
    let mut m = HashMap::new();
    for part in qs.split('&') {
        if let Some((k, v)) = part.split_once('=') {
            m.insert(url_decode(k), url_decode(v));
        }
    }
    m
}

fn canonical_json(v: &Value) -> String {
    match v {
        Value::Object(map) => {
            let mut keys: Vec<_> = map.keys().cloned().collect();
            keys.sort();
            let inner: Vec<String> = keys
                .iter()
                .map(|k| format!("{}:{}", serde_json::to_string(k).unwrap(), canonical_json(&map[k])))
                .collect();
            format!("{{{}}}", inner.join(","))
        }
        Value::Array(arr) => {
            let inner: Vec<String> = arr.iter().map(canonical_json).collect();
            format!("[{}]", inner.join(","))
        }
        _ => serde_json::to_string(v).unwrap(),
    }
}

fn occupancy_wires_doc(set_id: &str, wires: &Value, as_of: &str) -> Value {
    let mut canonical = wires.as_array().cloned().unwrap_or_default();
    canonical.sort_by(|a, b| {
        let ai = s(a.get("ballot_id"));
        let bi = s(b.get("ballot_id"));
        if ai != bi {
            return ai.cmp(&bi);
        }
        s(a.get("id")).cmp(&s(b.get("id")))
    });
    let raw = canonical_json(&Value::Array(canonical));
    json!({
        "@type":"ZTE.OccupancyWires",
        "image_set_id":set_id,
        "wires":wires,
        "wires_sha256":sha_hex(raw.as_bytes()),
        "as_of":as_of
    })
}

fn fingerprint(wires: &Value) -> String {
    let arr = wires.as_array().cloned().unwrap_or_default();
    let mut rows: Vec<(String, String)> = arr
        .iter()
        .map(|w| {
            let mut marks = w.get("marks").and_then(|m| m.as_array()).cloned().unwrap_or_default();
            marks.sort_by(|a, b| {
                let ao = s(a.get("option_id"));
                let bo = s(b.get("option_id"));
                if ao != bo {
                    return ao.cmp(&bo);
                }
                s(a.get("state")).cmp(&s(b.get("state")))
            });
            let parts: Vec<String> = marks
                .iter()
                .map(|m| format!("{}={}", s(m.get("option_id")), s(m.get("state"))))
                .collect();
            (s(w.get("ballot_id")), parts.join(","))
        })
        .collect();
    rows.sort();
    rows.iter()
        .map(|(id, marks)| format!("{id}:{marks}"))
        .collect::<Vec<_>>()
        .join("|")
}

fn has_wires(r: &Report) -> bool {
    matches!(&r.wires, Some(Value::Array(_)))
}

fn has_hashes(r: &Report) -> bool {
    !r.cvr.is_empty() && !r.err_hash.is_empty() && !r.log.is_empty()
}

fn agreement_shell(set_id: &str, ids: &[String], stamp: &str, status: &str) -> Value {
    json!({
        "@type":"ZTE.CounterAgreement",
        "image_set_id":set_id,
        "status":status,
        "counter_ids":ids,
        "decided_at":stamp
    })
}

fn compare_occupancy(reports: &[Report], set_id: &str, stamp: &str) -> Result<(Value, Option<Value>), String> {
    if reports.len() != 3 {
        return Err("agreement needs exactly three counters".into());
    }
    let mut seen = HashMap::new();
    let mut ids = Vec::new();
    let mut fps = Vec::new();
    for r in reports {
        if r.counter_id.is_empty() || seen.contains_key(&r.counter_id) {
            return Err("counter_ids must be distinct".into());
        }
        seen.insert(r.counter_id.clone(), ());
        ids.push(r.counter_id.clone());
        fps.push(fingerprint(r.wires.as_ref().unwrap_or(&Value::Null)));
    }
    let agreed = fps[0] == fps[1] && fps[1] == fps[2];
    let agr = agreement_shell(set_id, &ids, stamp, if agreed { "agreed" } else { "disagreed" });
    if agreed {
        return Ok((agr, None));
    }
    Ok((
        agr,
        Some(json!({
            "@type":"ZTE.CounterDisagreement",
            "image_set_id":set_id,
            "counter_ids":ids,
            "summary":"occupancy WireBallot marks differ; no silent average",
            "detected_at":stamp
        })),
    ))
}

fn compare_hashes(reports: &[Report], set_id: &str, stamp: &str) -> Result<(Value, Option<Value>), String> {
    if reports.len() != 3 {
        return Err("agreement needs exactly three counters".into());
    }
    let mut seen = HashMap::new();
    let mut ids = Vec::new();
    let first = (reports[0].cvr.clone(), reports[0].err_hash.clone(), reports[0].log.clone());
    let mut agreed = true;
    for r in reports {
        if r.counter_id.is_empty() || seen.contains_key(&r.counter_id) {
            return Err("counter_ids must be distinct".into());
        }
        seen.insert(r.counter_id.clone(), ());
        ids.push(r.counter_id.clone());
        if (r.cvr.clone(), r.err_hash.clone(), r.log.clone()) != first {
            agreed = false;
        }
    }
    let agr = agreement_shell(set_id, &ids, stamp, if agreed { "agreed" } else { "disagreed" });
    if agreed {
        return Ok((agr, None));
    }
    Ok((
        agr,
        Some(json!({
            "@type":"ZTE.CounterDisagreement",
            "image_set_id":set_id,
            "counter_ids":ids,
            "summary":"CVR/ERR/log hashes differ; no silent average",
            "detected_at":stamp
        })),
    ))
}

fn decide_agreement(reports: &[Report], set_id: &str, stamp: &str) -> Result<(Value, Option<Value>), String> {
    let occ = reports.iter().all(has_wires);
    let hashes = reports.iter().all(has_hashes);
    if !occ && !hashes {
        return Err("need wires or NIST hashes".into());
    }
    let mut agr = None;
    let mut dis = None;
    if occ {
        let (a, d) = compare_occupancy(reports, set_id, stamp)?;
        agr = Some(a);
        dis = d;
    }
    if hashes {
        let (ha, hd) = compare_hashes(reports, set_id, stamp)?;
        if agr.is_none() || (dis.is_none() && hd.is_some()) || dis.is_none() {
            agr = Some(ha);
            dis = hd;
        }
    }
    Ok((agr.unwrap(), dis))
}

fn same_payload(a: &Report, b: &Report) -> bool {
    serde_json::to_string(&a.wires).unwrap_or_default() == serde_json::to_string(&b.wires).unwrap_or_default()
        && a.cvr == b.cvr
        && a.err_hash == b.err_hash
        && a.log == b.log
}

fn report_json(r: &Report) -> Value {
    json!({
        "counter_id":r.counter_id,
        "image_set_id":r.image_set_id,
        "wires":r.wires,
        "cvr_report_sha256":r.cvr,
        "contest_result_sha256":r.err_hash,
        "interpretation_log_sha256":r.log,
        "completed_at":r.completed_at
    })
}

fn permute_items(items: &[Value], seed: &str) -> Vec<Value> {
    let mut out = items.to_vec();
    let n = out.len();
    for i in (1..n).rev() {
        let d = Sha256::digest(format!("zte-count:{seed}:{i}").as_bytes());
        let j = u64::from_be_bytes(d[..8].try_into().unwrap()) as usize % (i + 1);
        out.swap(i, j);
    }
    out
}

fn item_id(v: &Value) -> String {
    if let Some(s) = v.as_str() {
        return s.to_string();
    }
    for k in ["ballot_id", "png_sha256", "id"] {
        let t = s(v.get(k));
        if !t.is_empty() {
            return t;
        }
    }
    String::new()
}

fn virtual_shuffle(items: &[Value], seed: &str, counter_id: &str, set_id: &str, at: &str) -> (Value, Vec<Value>) {
    let order_items = permute_items(items, seed);
    let ids: Vec<String> = order_items.iter().map(item_id).collect();
    let raw = serde_json::to_string(&ids).unwrap();
    let rec = json!({
        "@type":"ZTE.VirtualShuffle",
        "image_set_id":set_id,
        "counter_id":counter_id,
        "seed":seed,
        "order":ids,
        "order_sha256":sha_hex(raw.as_bytes()),
        "shuffled_at":at
    });
    (rec, order_items)
}

fn decode_png_rgba(bytes: &[u8]) -> Result<(u32, u32, Vec<u8>), String> {
    let decoder = png::Decoder::new(Cursor::new(bytes));
    let mut reader = decoder.read_info().map_err(|e| e.to_string())?;
    let mut buf = vec![0; reader.output_buffer_size()];
    let info = reader.next_frame(&mut buf).map_err(|e| e.to_string())?;
    buf.truncate(info.buffer_size());
    let w = info.width;
    let h = info.height;
    let rgba = match info.color_type {
        png::ColorType::Rgba => buf,
        png::ColorType::Rgb => {
            let mut out = Vec::with_capacity((w * h * 4) as usize);
            for c in buf.chunks(3) {
                out.extend_from_slice(&[c[0], c[1], c[2], 255]);
            }
            out
        }
        png::ColorType::Grayscale => {
            let mut out = Vec::with_capacity((w * h * 4) as usize);
            for g in buf {
                out.extend_from_slice(&[g, g, g, 255]);
            }
            out
        }
        png::ColorType::GrayscaleAlpha => {
            let mut out = Vec::with_capacity((w * h * 4) as usize);
            for c in buf.chunks(2) {
                out.extend_from_slice(&[c[0], c[0], c[0], c[1]]);
            }
            out
        }
        png::ColorType::Indexed => return Err("indexed PNG not supported".into()),
    };
    Ok((w, h, rgba))
}

fn encode_png_rgba(w: u32, h: u32, rgba: &[u8]) -> Result<Vec<u8>, String> {
    let mut out = Vec::new();
    {
        let mut encoder = png::Encoder::new(&mut out, w, h);
        encoder.set_color(png::ColorType::Rgba);
        encoder.set_depth(png::BitDepth::Eight);
        let mut writer = encoder.write_header().map_err(|e| e.to_string())?;
        writer.write_image_data(rgba).map_err(|e| e.to_string())?;
    }
    Ok(out)
}

fn crop_rect(w: u32, h: u32, rgba: &[u8], x: i64, y: i64, cw: i64, ch: i64) -> Result<Vec<u8>, String> {
    let x0 = x.max(0) as u32;
    let y0 = y.max(0) as u32;
    let x1 = ((x + cw).max(0) as u32).min(w);
    let y1 = ((y + ch).max(0) as u32).min(h);
    if x1 <= x0 || y1 <= y0 {
        return encode_png_rgba(0, 0, &[]);
    }
    let nw = x1 - x0;
    let nh = y1 - y0;
    let mut out = vec![0u8; (nw * nh * 4) as usize];
    for yy in y0..y1 {
        let src = ((yy * w + x0) * 4) as usize;
        let dst = (((yy - y0) * nw) * 4) as usize;
        let n = (nw * 4) as usize;
        out[dst..dst + n].copy_from_slice(&rgba[src..src + n]);
    }
    encode_png_rgba(nw, nh, &out)
}

fn crop_writeins(book: &Value, wire: &Value, png: &[u8]) -> Result<(Vec<Value>, HashMap<String, Vec<u8>>), String> {
    let mut occupied = HashMap::new();
    if let Some(marks) = wire.get("marks").and_then(|m| m.as_array()) {
        for m in marks {
            if s(m.get("state")) == "mark" {
                let oid = s(m.get("option_id"));
                if !oid.is_empty() {
                    occupied.insert(oid, ());
                }
            }
        }
    }
    let (iw, ih, rgba) = decode_png_rgba(png)?;
    let mut listed = Vec::new();
    let mut blobs = HashMap::new();
    const PAGE_H: i64 = 3300;
    let faces = book.get("faces").and_then(|f| f.as_array()).cloned().unwrap_or_default();
    for face in faces {
        let page = as_i(face.get("page")).max(1);
        let y_off = (page - 1) * PAGE_H;
        let boxes = face
            .get("write_in_boxes")
            .and_then(|b| b.as_array())
            .cloned()
            .unwrap_or_default();
        for boxv in boxes {
            let oid = s(boxv.get("option_id"));
            if !occupied.contains_key(&oid) {
                continue;
            }
            let x = as_i(boxv.get("x"));
            let y = as_i(boxv.get("y")) + y_off;
            let w = as_i(boxv.get("width"));
            let h = as_i(boxv.get("height"));
            let blob = crop_rect(iw, ih, &rgba, x, y, w, h)?;
            let cid = uuidv7();
            listed.push(json!({
                "@type":"ZTE.WriteInCrop","id":cid,
                "ballot_id":s(wire.get("ballot_id")),
                "contest_id":s(boxv.get("contest_id")),
                "option_id":oid,"width":w,"height":h
            }));
            blobs.insert(cid, blob);
        }
    }
    let _ = (iw, ih);
    Ok((listed, blobs))
}

fn resolve_writein(marks: &[Value], registered: &[String], crop_id: &str, stamp: &str) -> Result<Value, String> {
    if marks.len() < 2 {
        return Err("write-in marking needs at least two people".into());
    }
    let mut allowed: HashMap<String, ()> = HashMap::new();
    allowed.insert("not_on_list".into(), ());
    for r in registered {
        allowed.insert(r.clone(), ());
    }
    let mut choices = Vec::new();
    let mut actors = Vec::new();
    for m in marks {
        let ch = s(m.get("choice"));
        if !allowed.contains_key(&ch) {
            return Err("choice is not on the pre-registered list".into());
        }
        choices.push(ch);
        actors.push(m.get("actor_id").cloned().unwrap_or(Value::Null));
    }
    if choices.iter().all(|c| c == &choices[0]) {
        return Ok(json!({
            "status":"agreed","choice":choices[0],"crop_id":crop_id,
            "decided_at":stamp,"disagreement":Value::Null
        }));
    }
    Ok(json!({
        "status":"disagreed","choice":Value::Null,"crop_id":crop_id,"decided_at":stamp,
        "disagreement":{
            "@type":"ZTE.WriteInDisagreement","crop_id":crop_id,
            "actor_ids":actors,"choices":choices,
            "summary":"human write-in marks differ; no silent majority",
            "detected_at":stamp
        }
    }))
}

fn handle(stream: &mut TcpStream, st: &Mutex<Store>, reg: &Arc<zte_timer::Registry>) {
    let Some((method, path, headers, body)) = read_req(stream) else {
        return;
    };
    let path_only = path.split('?').next().unwrap_or(path.as_str());
    if method == "GET" && path_only == "/metrics" {
        let start = std::time::Instant::now();
        write_json(stream, 200, &reg.export(), &cache());
        reg.observe("get.metrics", start.elapsed(), 200);
        return;
    }
    let actor = headers.get("x-zte-actor-key-id").map(|s| s.as_str()).unwrap_or("");
    let _g = zte_timer::Guard::start(Arc::clone(reg), &path, &method, actor);
    if method == "GET" && path == "/health" {
        write_json(
            stream,
            200,
            &json!({"ok":true,"service":"counting","runtime":"rust","observability":"Null"}),
            &[],
        );
        return;
    }
    if headers
        .get("content-type")
        .map(|c| c.to_ascii_lowercase().contains("xml"))
        .unwrap_or(false)
    {
        err(stream, 400, "xml_forbidden", "XML is not on the ZTE wire");
        return;
    }
    if method == "GET" && path.starts_with("/writein-crops/") {
        let cid = path.trim_start_matches("/writein-crops/");
        let g = st.lock().unwrap();
        match g.writein_png.get(cid) {
            Some(data) => write_http(
                stream,
                200,
                "OK",
                &[("Content-Type", "image/png".into())],
                data,
            ),
            None => err(stream, 404, "unknown_crop", cid),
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

fn command(stream: &mut TcpStream, st: &Mutex<Store>, name: &str, body: &[u8]) {
    if ["HardDelete", "HardDeleteVoter", "PurgeVoter", "EraseVoter"].contains(&name) {
        err(stream, 400, "hard_delete_forbidden", "Hard erase is a bug. Soft-delete only.");
        return;
    }
    let env: Value = serde_json::from_slice(body).unwrap_or(json!({}));
    let b = env.get("body").cloned().unwrap_or(json!({}));
    match name {
        "RecordCounterReport" => record_report(stream, st, &b),
        "RecordVirtualShuffle" => record_shuffle(stream, st, &b),
        "TriggerMulligan" => record_mulligan(stream, st, &b),
        "CropOccupiedWriteIns" => crop_occupied(stream, st, &b),
        "RecordWriteInMarks" => record_writein(stream, st, &b),
        _ => err(stream, 404, "unknown_command", &format!("no handler for {name}")),
    }
}

fn record_report(stream: &mut TcpStream, st: &Mutex<Store>, b: &Value) {
    let mut r = Report {
        counter_id: s(b.get("counter_id")).trim().to_string(),
        image_set_id: s(b.get("image_set_id")).trim().to_string(),
        wires: b.get("wires").cloned(),
        cvr: s(b.get("cvr_report_sha256")),
        err_hash: s(b.get("contest_result_sha256")),
        log: s(b.get("interpretation_log_sha256")),
        completed_at: s(b.get("completed_at")),
    };
    if r.counter_id.is_empty() || r.image_set_id.is_empty() {
        err(stream, 400, "missing_field", "body.counter_id and body.image_set_id required");
        return;
    }
    if !has_wires(&r) && !has_hashes(&r) {
        err(stream, 400, "missing_payload", "body.wires or NIST hashes required");
        return;
    }
    if r.completed_at.is_empty() {
        r.completed_at = utc_now();
    }
    let mut g = st.lock().unwrap();
    let set_id = r.image_set_id.clone();
    {
        let bucket = g.reports.entry(set_id.clone()).or_default();
        for existing in bucket.iter() {
            if existing.counter_id == r.counter_id {
                if same_payload(existing, &r) {
                    write_json(
                        stream,
                        200,
                        &json!({"accepted":true,"status":"accepted","body":report_json(existing)}),
                        &[],
                    );
                    return;
                }
                err(stream, 409, "duplicate_counter", "that counter already reported a different payload");
                return;
            }
        }
        if bucket.len() >= 3 {
            err(stream, 409, "triple_full", "already have three counters for this set");
            return;
        }
        bucket.push(r.clone());
        if bucket.len() < 3 {
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","body":report_json(&r)}),
                &[],
            );
            return;
        }
    }
    let stamp = utc_now();
    let reports = g.reports.get(&set_id).cloned().unwrap_or_default();
    match decide_agreement(&reports, &set_id, &stamp) {
        Err(e) => {
            if let Some(bucket) = g.reports.get_mut(&set_id) {
                bucket.pop();
            }
            err(stream, 400, "missing_payload", &e);
        }
        Ok((mut agr, dis)) => {
            g.agreements.insert(set_id.clone(), agr.clone());
            if let Some(d) = dis {
                g.disagreements.insert(set_id.clone(), d.clone());
                g.disagreed.insert(set_id, true);
                err_body(
                    stream,
                    409,
                    "counter_disagreement",
                    "counters disagree; no silent average",
                    json!({"body": d}),
                );
                return;
            }
            if let Some(first) = reports.first() {
                if has_wires(first) {
                    if let Some(w) = &first.wires {
                        g.wires.insert(set_id.clone(), w.clone());
                        let doc = occupancy_wires_doc(&set_id, w, &stamp);
                        agr["occupancy_sha256"] = doc["wires_sha256"].clone();
                        g.agreements.insert(set_id, agr.clone());
                    }
                }
            }
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","body":report_json(&r),"agreement":agr}),
                &[],
            );
        }
    }
}

fn record_shuffle(stream: &mut TcpStream, st: &Mutex<Store>, b: &Value) {
    let seed = s(b.get("seed")).trim().to_string();
    let counter_id = s(b.get("counter_id")).trim().to_string();
    let set_id = s(b.get("image_set_id")).trim().to_string();
    if seed.is_empty() || counter_id.is_empty() || set_id.is_empty() {
        err(stream, 400, "missing_field", "body.seed, counter_id, and image_set_id required");
        return;
    }
    let items = b.get("items").and_then(|x| x.as_array()).cloned().unwrap_or_default();
    if items.is_empty() {
        err(stream, 400, "missing_items", "body.items is the committed set");
        return;
    }
    let mut at = s(b.get("shuffled_at"));
    if at.is_empty() {
        at = utc_now();
    }
    let (rec, order_items) = virtual_shuffle(&items, &seed, &counter_id, &set_id, &at);
    let key = format!("{set_id}:{counter_id}");
    let mut g = st.lock().unwrap();
    if let Some(existing) = g.shuffles.get(&key) {
        if s(existing.get("order_sha256")) == s(rec.get("order_sha256")) && s(existing.get("seed")) == seed {
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","body":existing}),
                &[],
            );
            return;
        }
        err(stream, 409, "duplicate_shuffle", "that counter already shuffled this set differently");
        return;
    }
    g.shuffles.insert(key, rec.clone());
    write_json(
        stream,
        200,
        &json!({"accepted":true,"status":"accepted","body":rec,"items":order_items}),
        &[],
    );
}

fn record_mulligan(stream: &mut TcpStream, st: &Mutex<Store>, b: &Value) {
    let reason = s(b.get("reason")).trim().to_string();
    if reason.is_empty() {
        err(stream, 400, "missing_reason", "body.reason required");
        return;
    }
    let mut rec = json!({"@type":"ZTE.Mulligan","reason":reason,"recorded_at":utc_now()});
    let contest = s(b.get("contest_id"));
    if !contest.is_empty() {
        rec["contest_id"] = json!(contest);
    }
    let set_id = s(b.get("image_set_id"));
    if !set_id.is_empty() {
        rec["image_set_id"] = json!(set_id);
    }
    st.lock().unwrap().mulligans.push(rec.clone());
    write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":rec}), &[]);
}

fn crop_occupied(stream: &mut TcpStream, st: &Mutex<Store>, b: &Value) {
    let book = b.get("book");
    let wire = b.get("wire");
    let b64 = s(b.get("png_base64"));
    if book.is_none() || wire.is_none() || b64.trim().is_empty() {
        err(stream, 400, "missing_field", "body.book, wire, and png_base64 required");
        return;
    }
    let Ok(png) = base64::engine::general_purpose::STANDARD.decode(b64.trim()) else {
        err(stream, 400, "bad_png", "png_base64 is not base64");
        return;
    };
    if png.len() < 4 || &png[..4] != b"\x89PNG" {
        err(stream, 400, "not_png", "camera ingest is PNG");
        return;
    }
    match crop_writeins(book.unwrap(), wire.unwrap(), &png) {
        Err(e) => err(stream, 400, "crop_failed", &e),
        Ok((listed, blobs)) => {
            let mut g = st.lock().unwrap();
            for rec in &listed {
                let id = s(rec.get("id"));
                if let Some(blob) = blobs.get(&id) {
                    g.writein_crops.insert(id.clone(), rec.clone());
                    g.writein_png.insert(id, blob.clone());
                }
            }
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","crops":listed}),
                &[],
            );
        }
    }
}

fn record_writein(stream: &mut TcpStream, st: &Mutex<Store>, b: &Value) {
    let cid = s(b.get("crop_id")).trim().to_string();
    if cid.is_empty() {
        err(stream, 400, "missing_field", "body.crop_id required");
        return;
    }
    let registered: Vec<String> = b
        .get("registered")
        .and_then(|x| x.as_array())
        .map(|a| a.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect())
        .unwrap_or_default();
    let marks = b.get("marks").and_then(|x| x.as_array()).cloned().unwrap_or_default();
    let mut stamp = s(b.get("decided_at"));
    if stamp.is_empty() {
        stamp = utc_now();
    }
    let mut g = st.lock().unwrap();
    if !g.writein_crops.contains_key(&cid) {
        err(stream, 404, "unknown_crop", &cid);
        return;
    }
    match resolve_writein(&marks, &registered, &cid, &stamp) {
        Err(e) => err(stream, 400, "bad_marks", &e),
        Ok(out) => {
            if let Some(existing) = g.writein_marks.get(&cid) {
                if s(existing.get("status")) == s(out.get("status"))
                    && existing.get("choice") == out.get("choice")
                {
                    write_json(
                        stream,
                        200,
                        &json!({"accepted":true,"status":"accepted","body":existing}),
                        &[],
                    );
                    return;
                }
                err(stream, 409, "duplicate_marks", "that crop already has a different human resolution");
                return;
            }
            g.writein_marks.insert(cid.clone(), out.clone());
            if out.get("disagreement").map(|d| !d.is_null()).unwrap_or(false) {
                let dis = out.get("disagreement").cloned().unwrap();
                g.writein_dis.insert(cid, dis.clone());
                err_body(
                    stream,
                    409,
                    "writein_disagreement",
                    "human write-in marks differ; no silent majority",
                    json!({"body": dis}),
                );
                return;
            }
            write_json(stream, 200, &json!({"accepted":true,"status":"accepted","body":out}), &[]);
        }
    }
}

fn query(stream: &mut TcpStream, st: &Mutex<Store>, name: &str, qs: &str) {
    let q = qmap(qs);
    let id = q.get("id").cloned().unwrap_or_default();
    let g = st.lock().unwrap();
    match name {
        "CounterAgreement" => {
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is the image_set_id");
                return;
            }
            match g.agreements.get(&id) {
                None => {
                    let n = g.reports.get(&id).map(|v| v.len()).unwrap_or(0);
                    err(stream, 409, "incomplete_triple", &format!("need three reports; have {n}"));
                }
                Some(agr) => {
                    let mut payload = json!({"body": agr});
                    if let Some(dis) = g.disagreements.get(&id) {
                        payload["disagreement"] = dis.clone();
                    }
                    write_json(stream, 200, &payload, &cache());
                }
            }
        }
        "CounterDisagreement" => {
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is the image_set_id");
                return;
            }
            match g.disagreements.get(&id) {
                Some(dis) => write_json(stream, 200, &json!({"body": dis}), &cache()),
                None => err(stream, 404, "unknown_disagreement", &id),
            }
        }
        "OccupancyWires" => {
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is the image_set_id");
                return;
            }
            if g.disagreed.get(&id).copied().unwrap_or(false) {
                err(stream, 409, "counter_disagreement", "counters disagree; no occupancy to audit");
                return;
            }
            match g.wires.get(&id) {
                Some(w) => write_json(stream, 200, &json!({"body": occupancy_wires_doc(&id, w, &utc_now())}), &cache()),
                None => err(stream, 409, "no_agreed_occupancy", "need three matching occupancy reports"),
            }
        }
        "VirtualShuffle" => {
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is image_set_id:counter_id");
                return;
            }
            if let Some(rec) = g.shuffles.get(&id) {
                write_json(stream, 200, &json!({"body": rec}), &cache());
                return;
            }
            if let Some(rec) = g.shuffles.values().find(|v| s(v.get("image_set_id")) == id) {
                write_json(stream, 200, &json!({"body": rec}), &cache());
            } else {
                err(stream, 404, "unknown_shuffle", &id);
            }
        }
        "Mulligan" => {
            if g.mulligans.is_empty() {
                err(stream, 404, "unknown_mulligan", &id);
            } else {
                write_json(stream, 200, &json!({"body": g.mulligans.last()}), &cache());
            }
        }
        "OccupancyTamper" => {
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is the image_set_id");
                return;
            }
            match g.tampers.get(&id) {
                Some(rec) => write_json(stream, 200, &json!({"body": rec}), &cache()),
                None => err(stream, 404, "unknown_tamper", &id),
            }
        }
        "WriteInMarks" => {
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is the crop_id");
                return;
            }
            match g.writein_marks.get(&id) {
                Some(rec) => write_json(stream, 200, &json!({"body": rec}), &cache()),
                None => err(stream, 404, "unknown_writein_marks", &id),
            }
        }
        "WriteInDisagreement" => {
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is the crop_id");
                return;
            }
            match g.writein_dis.get(&id) {
                Some(rec) => write_json(stream, 200, &json!({"body": rec}), &cache()),
                None => err(stream, 404, "unknown_writein_disagreement", &id),
            }
        }
        _ => err(stream, 404, "unknown_query", &format!("no handler for {name}")),
    }
}

fn main() {
    let listen = env::args()
        .position(|a| a == "-listen")
        .and_then(|i| env::args().nth(i + 1))
        .unwrap_or_else(|| "127.0.0.1:8002".into());
    let listener = TcpListener::bind(&listen).expect("bind");
    println!("READY {}", listener.local_addr().unwrap());
    let reg = Arc::new(zte_timer::Registry::new());
    let st = Arc::new(Mutex::new(Store {
        reports: HashMap::new(),
        agreements: HashMap::new(),
        disagreements: HashMap::new(),
        wires: HashMap::new(),
        disagreed: HashMap::new(),
        shuffles: HashMap::new(),
        mulligans: Vec::new(),
        writein_crops: HashMap::new(),
        writein_png: HashMap::new(),
        writein_marks: HashMap::new(),
        writein_dis: HashMap::new(),
        tampers: HashMap::new(),
    }));
    for stream in listener.incoming() {
        if let Ok(mut s) = stream {
            let st = st.clone();
            let reg = reg.clone();
            std::thread::spawn(move || handle(&mut s, &st, &reg));
        }
    }
}
