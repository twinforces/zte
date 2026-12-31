//! Voter-list CQRS HTTP in Rust. Python is tests only.
mod matrix;
mod vouch;

use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};
use std::collections::{HashMap, HashSet};
use std::env;
use std::fs;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

struct Voter {
    id: String,
    given: String,
    family: String,
    precinct: String,
    valid: bool,
    created_at: String,
    extra: Map<String, Value>,
}

struct Proposal {
    command: String,
    body: Map<String, Value>,
    status: String,
    sigs: HashMap<String, String>,
}

struct CanaryEnv {
    stuffed: usize,
    remaining: usize,
}

struct HwKey {
    seat: String,
    valid: bool,
    scope: String,
    email: String,
    role: String,
    vouched_by: Option<String>,
    may_enroll: Option<String>,
    may_commands: Option<String>,
}

struct Revoked {
    ids: HashSet<String>,
    loaded: Option<Instant>,
    ttl: Duration,
}

struct Ledger {
    keys: HashMap<String, HwKey>,
    revoked: Revoked,
    proposals: HashMap<String, Proposal>,
    voters: HashMap<String, Voter>,
    frozen: HashMap<String, Voter>,
    cutoff: Option<String>,
    idem: HashMap<String, Value>,
    contests: HashMap<String, Value>,
    parties: HashMap<String, Value>,
    nist: HashMap<String, Value>,
    envelopes: HashMap<String, CanaryEnv>,
    slips: HashMap<String, bool>,
    claims: HashMap<String, Value>,
    committed_u: HashMap<String, bool>,
    challenges: HashMap<String, bool>,
    compensations: Vec<Value>,
    facts: Vec<Value>,
}

fn bind_sha(coupon: &str, printed: &str) -> String {
    let mut h = Sha256::new();
    h.update(b"ZTE.CanaryBind\n");
    h.update(coupon.as_bytes());
    h.update(printed.as_bytes());
    format!("{:x}", h.finalize())
}

fn coupon_sha(coupon: &str) -> String {
    let mut h = Sha256::new();
    h.update(b"ZTE.CanaryCoupon\n");
    h.update(coupon.as_bytes());
    format!("{:x}", h.finalize())
}

fn file_sha256(path: &std::path::Path) -> Value {
    match fs::read(path) {
        Ok(bytes) => {
            let mut hasher = Sha256::new();
            hasher.update(&bytes);
            Value::String(format!("{:x}", hasher.finalize()))
        }
        Err(_) => Value::Null,
    }
}

fn signed_hash_body() -> Value {
    let counters = occupancy_counters();
    let mut components = Vec::new();
    let mut missing = Vec::new();
    if let Value::Array(rows) = &counters {
        for c in rows {
            let name = c.get("name").and_then(Value::as_str).unwrap_or("").to_string();
            if c.get("binary_sha256").map(Value::is_null).unwrap_or(true) {
                missing.push(name.clone());
            }
            components.push(json!({
                "name": name,
                "language": c.get("language").cloned().unwrap_or(Value::Null),
                "source_sha256": c.get("source_sha256").cloned().unwrap_or(Value::Null),
                "binary_sha256": c.get("binary_sha256").cloned().unwrap_or(Value::Null),
            }));
        }
    }
    let payload = json!({
        "product": "ZTE",
        "components": components,
        "style_hashes": [],
    });
    let raw = serde_json::to_vec(&payload).unwrap_or_else(|_| b"{}".to_vec());
    let mut hasher = Sha256::new();
    hasher.update(&raw);
    let report = format!("{:x}", hasher.finalize());
    json!({
        "@type": "ZTE.SignedHashValidation",
        "standard": "VVSG 2.0 TA3.2-E",
        "product": "ZTE",
        "report_sha256": report,
        "components": components,
        "style_hashes": [],
        "dont_know_binaries": missing,
        "note": "Hex of SHA-256 of canonical component hashes. Empty binary is Don't Know, not a failed gather. Not check.voting.works.",
    })
}

fn occupancy_counters() -> Value {
    let root = matrix::repo_root().unwrap_or_else(|| std::env::current_dir().unwrap_or_default());
    let specs = [
        (
            "zte-counter-cpp",
            "C++",
            "services/counters/cpp/counter.cpp",
            "services/counters/cpp/build/zte-counter-cpp",
        ),
        (
            "zte-counter-go",
            "Go",
            "services/counters/go/main.go",
            "services/counters/go/build/zte-counter-go",
        ),
        (
            "zte-counter-rust",
            "Rust",
            "services/counters/rust/src/main.rs",
            "services/counters/rust/target/release/zte-counter-rust",
        ),
    ];
    Value::Array(
        specs
            .iter()
            .map(|(name, lang, src, bin)| {
                json!({
                    "name": name,
                    "language": lang,
                    "source_sha256": file_sha256(&root.join(src)),
                    "binary_sha256": file_sha256(&root.join(bin)),
                })
            })
            .collect(),
    )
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
    format!("0190{:012x}{:016x}", ms & 0xffffffffffff, ms.wrapping_mul(7919))
}

fn revoke_ttl() -> Duration {
    env::var("ZTE_REVOKE_CACHE_TTL_SECONDS")
        .ok()
        .and_then(|s| s.parse::<f64>().ok())
        .filter(|n| *n > 0.0)
        .map(Duration::from_secs_f64)
        .unwrap_or(Duration::from_secs(5))
}

fn refresh_revoked(l: &mut Ledger) {
    if let Some(t) = l.revoked.loaded {
        if t.elapsed() < l.revoked.ttl {
            return;
        }
    }
    l.revoked.ids = l
        .keys
        .iter()
        .filter(|(_, k)| !k.valid)
        .map(|(id, _)| id.clone())
        .collect();
    l.revoked.loaded = Some(Instant::now());
}

fn seat_of(l: &Ledger, key: &str) -> String {
    if l.revoked.ids.contains(key) {
        return String::new();
    }
    l.keys
        .get(key)
        .filter(|k| k.valid)
        .map(|k| k.seat.clone())
        .unwrap_or_default()
}

fn role_of(l: &Ledger, key: &str) -> String {
    l.keys
        .get(key)
        .map(|k| {
            if k.role.is_empty() {
                "official".into()
            } else {
                k.role.clone()
            }
        })
        .unwrap_or_else(|| "official".into())
}

fn live_count(l: &Ledger, seat: &str) -> usize {
    l.keys.values().filter(|k| k.valid && k.seat == seat).count()
}

fn new_ledger() -> Ledger {
    let mut keys = HashMap::new();
    for s in ["gov", "party-a", "party-b", "civic", "auditor"] {
        keys.insert(
            s.to_string(),
            HwKey {
                seat: s.to_string(),
                valid: true,
                scope: "*".into(),
                email: String::new(),
                role: "official".into(),
                vouched_by: None,
                may_enroll: None,
                may_commands: None,
            },
        );
    }
    Ledger {
        keys,
        revoked: Revoked {
            ids: HashSet::new(),
            loaded: None,
            ttl: revoke_ttl(),
        },
        proposals: HashMap::new(),
        voters: HashMap::new(),
        frozen: HashMap::new(),
        cutoff: None,
        idem: HashMap::new(),
        contests: HashMap::new(),
        parties: HashMap::new(),
        nist: HashMap::new(),
        envelopes: HashMap::new(),
        slips: HashMap::new(),
        claims: HashMap::new(),
        committed_u: HashMap::new(),
        challenges: HashMap::new(),
        compensations: Vec::new(),
        facts: Vec::new(),
    }
}

fn note(l: &mut Ledger, fact_type: &str, actor: &str, mut body: Value) {
    if s(body.get("id")).is_empty() {
        body["id"] = json!(uuidv7());
    }
    if s(body.get("@type")).is_empty() {
        body["@type"] = json!(fact_type);
    }
    if s(body.get("at")).is_empty() {
        body["at"] = json!(utc_now());
    }
    if !actor.is_empty() && s(body.get("actor_key_id")).is_empty() {
        body["actor_key_id"] = json!(actor);
    }
    body["fact_type"] = json!(fact_type);
    l.facts.push(body);
}

fn history_lines(l: &Ledger, id: &str) -> Vec<Value> {
    let needle = format!("\"{}\"", id);
    l.facts
        .iter()
        .filter_map(|f| {
            let raw = f.to_string();
            if s(f.get("id")) != id && !raw.contains(&needle) {
                return None;
            }
            let mut why = s(f.get("reason"));
            if why.is_empty() {
                why = s(f.get("Description"));
            }
            let mut what = s(f.get("@type"));
            if what.is_empty() {
                what = s(f.get("fact_type"));
            }
            let mut who = s(f.get("actor_key_id"));
            if who.is_empty() {
                who = s(f.get("key_id"));
            }
            Some(json!({
                "@type": "ZTE.HistoryLine",
                "fact_id": s(f.get("id")),
                "who": who,
                "what": what,
                "when": s(f.get("at")),
                "why": why,
                "body": f,
            }))
        })
        .collect()
}

fn in_scope(k: &HwKey, precinct: &str) -> bool {
    if precinct.is_empty() {
        return true;
    }
    let scope = k.scope.trim();
    if scope.is_empty() || scope == "*" {
        return true;
    }
    scope.split(',').any(|p| p.trim() == precinct)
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

fn write_json(stream: &mut TcpStream, status: u16, v: &Value, extra: &[(&str, &str)]) {
    let body = v.to_string();
    let mut hs = vec![("Content-Type", "application/json")];
    hs.extend_from_slice(extra);
    let reason = match status {
        200 => "OK",
        400 => "Bad Request",
        401 => "Unauthorized",
        403 => "Forbidden",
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

fn s(v: Option<&Value>) -> String {
    v.and_then(|x| x.as_str()).unwrap_or("").to_string()
}

fn read_req(stream: &mut TcpStream) -> Option<(String, String, HashMap<String, String>, Vec<u8>)> {
    let mut buf = Vec::new();
    let mut tmp = [0u8; 4096];
    loop {
        let n = stream.read(&mut tmp).ok()?;
        if n == 0 {
            break;
        }
        buf.extend_from_slice(&tmp[..n]);
        if buf.windows(4).any(|w| w == b"\r\n\r\n") {
            break;
        }
        if buf.len() > 1_000_000 {
            return None;
        }
    }
    let text = String::from_utf8_lossy(&buf);
    let (head, rest) = text.split_once("\r\n\r\n")?;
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
    let mut body = rest.as_bytes().to_vec();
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

fn handle(stream: &mut TcpStream, led: &Mutex<Ledger>, reg: &Arc<zte_timer::Registry>) {
    let Some((method, path, headers, body)) = read_req(stream) else {
        return;
    };
    let path_only = path.split('?').next().unwrap_or(path.as_str());
    if method == "GET" && path_only == "/metrics" {
        let start = std::time::Instant::now();
        write_json(
            stream,
            200,
            &reg.export(),
            &[("Cache-Control", "no-store")],
        );
        reg.observe("get.metrics", start.elapsed(), 200);
        return;
    }
    let actor = headers.get("x-zte-actor-key-id").map(|s| s.as_str()).unwrap_or("");
    let _g = zte_timer::Guard::start(Arc::clone(reg), &path, &method, actor);
    if method == "GET" && path == "/health" {
        write_json(
            stream,
            200,
            &json!({"ok":true,"service":"registration","runtime":"rust","ledger":"memory"}),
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
    if method == "POST" && path.starts_with("/commands/") {
        command(stream, led, path.trim_start_matches("/commands/"), &body);
        return;
    }
    if method == "GET" && path.starts_with("/queries/") {
        let (name, qs) = path[9..].split_once('?').unwrap_or((&path[9..], ""));
        query(stream, led, name, qs, headers.get("x-zte-actor-key-id").cloned());
        return;
    }
    err(stream, 404, "not_found", &path);
}

fn command(stream: &mut TcpStream, led: &Mutex<Ledger>, name: &str, body: &[u8]) {
    if ["HardDelete", "HardDeleteVoter", "PurgeVoter", "EraseVoter"].contains(&name) {
        err(stream, 400, "hard_delete_forbidden", "Hard erase is a bug. Soft-delete only.");
        return;
    }
    let env: Value = serde_json::from_slice(body).unwrap_or(json!({}));
    let meta = env.get("meta").cloned().unwrap_or(json!({}));
    let b = env.get("body").cloned().unwrap_or(json!({}));
    let idem = s(meta.get("idempotency_key"));
    let actor = s(meta.get("actor_key_id"));
    let mut l = led.lock().unwrap();
    refresh_revoked(&mut l);
    if !idem.is_empty() {
        if let Some(prior) = l.idem.get(&idem) {
            write_json(stream, 200, &prior.clone(), &[]);
            return;
        }
    }
    let seat = seat_of(&l, &actor);
    if [
        "RegisterVoter",
        "SoftDeleteVoter",
        "EndorsePending",
        "PublishRollCutoff",
        "EnrollHardwareKey",
        "RevokeHardwareKey",
        "CompensateCommand",
        "DefineContest",
        "DefineOption",
        "DefineParty",
        "DefineReportingUnit",
        "SubmitElectionDefinition",
        "RecordElectionEvent",
        "IssueBallotSheet",
        "LoadCanaryEnvelope",
        "NoteImageCommitment",
    ]
    .contains(&name)
        && seat.is_empty()
    {
        err(stream, 401, "unknown_actor", "actor_key_id is not an enrolled seat");
        return;
    }
    if !seat.is_empty() {
        if matrix::role_refused(&role_of(&l, &actor), name) {
            err(stream, 403, "unauthorized_role", &format!("role cannot issue {name}"));
            return;
        }
        if let Some(k) = l.keys.get(&actor) {
            if !vouch::command_granted(k, name) {
                err(stream, 403, "command_not_granted", &format!("vouch does not grant {name}"));
                return;
            }
        }
    }
    match name {
        "RegisterVoter" => {
            for f in ["given_name", "family_name", "precinct_id"] {
                if s(b.get(f)).is_empty() {
                    err(stream, 400, "missing_field", &format!("body.{f} required"));
                    return;
                }
            }
            let precinct = s(b.get("precinct_id"));
            if let Some(k) = l.keys.get(&actor) {
                if !in_scope(k, &precinct) {
                    err(stream, 403, "out_of_scope", "this key is not enrolled for that precinct");
                    return;
                }
            }
            let pid = uuidv7();
            let mut sigs = HashMap::new();
            sigs.insert(seat.clone(), actor);
            l.proposals.insert(
                pid.clone(),
                Proposal {
                    command: name.into(),
                    body: b.as_object().cloned().unwrap_or_default(),
                    status: "pending".into(),
                    sigs,
                },
            );
            let (need, total) = matrix::policy_mn();
            let out = json!({"accepted":true,"ledger_tx_id":pid,"proposal_id":pid,"status":"pending","signatures":1,"m":need,"n":total});
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "SoftDeleteVoter" => {
            if s(b.get("record_id")).is_empty() {
                err(stream, 400, "missing_field", "body.record_id required");
                return;
            }
            let rid = s(b.get("record_id"));
            if let Some(v) = l.voters.get(&rid) {
                if let Some(k) = l.keys.get(&actor) {
                    if !in_scope(k, &v.precinct) {
                        err(stream, 403, "out_of_scope", "this key is not enrolled for that precinct");
                        return;
                    }
                }
            }
            let pid = uuidv7();
            let mut sigs = HashMap::new();
            sigs.insert(seat.clone(), actor);
            l.proposals.insert(
                pid.clone(),
                Proposal {
                    command: name.into(),
                    body: b.as_object().cloned().unwrap_or_default(),
                    status: "pending".into(),
                    sigs,
                },
            );
            let (need, total) = matrix::policy_mn();
            let out = json!({"accepted":true,"ledger_tx_id":pid,"proposal_id":pid,"status":"pending","signatures":1,"m":need,"n":total});
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "EndorsePending" => {
            let pid = s(b.get("proposal_id"));
            if pid.is_empty() {
                err(stream, 400, "missing_proposal", "body.proposal_id required");
                return;
            }
            let extra = {
                let p = match l.proposals.get_mut(&pid) {
                    Some(p) => p,
                    None => {
                        err(stream, 404, "not_found", "no such proposal");
                        return;
                    }
                };
                if p.status != "pending" {
                    err(stream, 409, "not_pending", "proposal already decided");
                    return;
                }
                if p.sigs.contains_key(&seat) {
                    err(stream, 409, "duplicate_seat", "this seat already signed");
                    return;
                }
                p.sigs.insert(seat, actor.clone());
                let n = p.sigs.len();
                let (need, total) = matrix::policy_mn();
                if (n as i64) < need {
                    let out = json!({"accepted":true,"ledger_tx_id":pid,"proposal_id":pid,"status":"pending","signatures":n,"m":need,"n":total});
                    if !idem.is_empty() {
                        l.idem.insert(idem, out.clone());
                    }
                    write_json(stream, 200, &out, &[]);
                    return;
                }
                p.status = "accepted".into();
                (p.command.clone(), p.body.clone())
            };
            let (cmd, body) = extra;
            let (need, total) = matrix::policy_mn();
            let mut out = json!({"accepted":true,"ledger_tx_id":uuidv7(),"proposal_id":pid,"status":"accepted","signatures":need,"m":need,"n":total});
            if cmd == "RegisterVoter" {
                let vid = uuidv7();
                let now = utc_now();
                l.voters.insert(
                    vid.clone(),
                    Voter {
                        id: vid.clone(),
                        given: s(body.get("given_name")),
                        family: s(body.get("family_name")),
                        precinct: s(body.get("precinct_id")),
                        valid: true,
                        created_at: now,
                        extra: body.clone(),
                    },
                );
                out["voter_id"] = json!(vid);
                note(
                    &mut l,
                    "ZTE.RegisterVoter",
                    &actor,
                    json!({"id":vid,"voter_id":vid,"given_name":s(body.get("given_name")),"family_name":s(body.get("family_name")),"precinct_id":s(body.get("precinct_id"))}),
                );
            } else if cmd == "SoftDeleteVoter" {
                let rid = s(body.get("record_id"));
                if let Some(v) = l.voters.get_mut(&rid) {
                    v.valid = false;
                }
                out["record_id"] = json!(rid);
                note(
                    &mut l,
                    "ZTE.SoftDeleteAttribution",
                    &actor,
                    json!({"record_id":rid,"valid":false,"reason":s(body.get("reason"))}),
                );
            }
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "PublishRollCutoff" => {
            let at = s(b.get("cutoff_at"));
            if at.is_empty() {
                err(stream, 400, "missing_cutoff", "body.cutoff_at required");
                return;
            }
            l.cutoff = Some(at.clone());
            l.frozen = l.voters.iter().map(|(k, v)| (k.clone(), Voter {
                id: v.id.clone(), given: v.given.clone(), family: v.family.clone(),
                precinct: v.precinct.clone(), valid: v.valid, created_at: v.created_at.clone(),
                extra: v.extra.clone(),
            })).collect();
            let out = json!({"accepted":true,"ledger_tx_id":uuidv7()});
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "EnrollHardwareKey" => {
            let Some(actor_key) = l.keys.get(&actor) else {
                err(stream, 401, "unknown_actor", "actor_key_id is not an enrolled seat");
                return;
            };
            let vouched = match vouch::check_vouch(&actor, actor_key, &b) {
                Ok(v) => v,
                Err(e) => {
                    let status = match e.code {
                        "unknown_actor" => 401,
                        "missing_field" => 400,
                        _ => 403,
                    };
                    err(stream, status, e.code, &e.message);
                    return;
                }
            };
            if l.keys.contains_key(&vouched.key_id) {
                err(stream, 409, "duplicate_key", "key_id already enrolled or revoked");
                return;
            }
            let mut target = s(b.get("seat_id"));
            if target.is_empty() {
                target = seat.clone();
            }
            if target != seat && seat != "gov" {
                err(stream, 403, "gov_required", "mapping a card onto another seat needs the government seat");
                return;
            }
            let kid = vouched.key_id.clone();
            l.keys.insert(
                kid.clone(),
                HwKey {
                    seat: target.clone(),
                    valid: true,
                    scope: vouched.scope.clone(),
                    email: vouched.email.clone(),
                    role: vouched.role.clone(),
                    vouched_by: Some(vouched.vouched_by.clone()),
                    may_enroll: vouched.may_enroll.clone(),
                    may_commands: vouched.may_commands.clone(),
                },
            );
            let out = json!({
                "accepted":true,"ledger_tx_id":uuidv7(),"key_id":kid,"seat_id":target,
                "email":vouched.email,"role":vouched.role,"precinct_scope":vouched.scope,
                "vouched_by":vouched.vouched_by,
                "may_enroll":vouched.may_enroll,
                "may_commands":vouched.may_commands
            });
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "RevokeHardwareKey" => {
            let kid = s(b.get("key_id"));
            let reason = s(b.get("reason"));
            if kid.is_empty() {
                err(stream, 400, "missing_field", "body.key_id required");
                return;
            }
            if reason.is_empty() {
                err(stream, 400, "missing_field", "body.reason required");
                return;
            }
            let Some(cur) = l.keys.get(&kid) else {
                err(stream, 404, "unknown_key", "key_id is not enrolled");
                return;
            };
            let actor_key = l.keys.get(&actor);
            let gov_root = actor_key.map(vouch::is_gov_root).unwrap_or(false);
            let gov_seat = actor_key.map(|k| k.seat == "gov").unwrap_or(false);
            let named = cur.vouched_by.as_deref() == Some(actor.as_str());
            if !gov_root && !named && !gov_seat {
                err(stream, 403, "not_your_vouch", "only the voucher or government may revoke this key");
                return;
            }
            let last = cur.valid && live_count(&l, &cur.seat) == 1;
            let already = !cur.valid;
            l.keys.get_mut(&kid).unwrap().valid = false;
            l.revoked.ids.insert(kid.clone());
            let out = json!({
                "accepted":true,"ledger_tx_id":uuidv7(),"key_id":kid,
                "last_key_for_seat":last,"already":already
            });
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "BeginPasskeyChallenge" => {
            let ch = uuidv7();
            l.challenges.insert(ch.clone(), true);
            write_json(
                stream,
                200,
                &json!({"accepted":true,"challenge":ch,"placeholder":true}),
                &[],
            );
        }
        "DefineContest" => {
            if seat != "gov" {
                err(stream, 403, "gov_required", "election definition needs the government seat");
                return;
            }
            let kind = s(b.get("kind"));
            if !contest_kind_ok(&kind) {
                err(stream, 400, "bad_kind", "kind must be a NIST contest class ZTE serves");
                return;
            }
            if kind == "candidate_office" && s(b.get("name")).is_empty() {
                err(stream, 400, "missing_field", "body.name required");
                return;
            }
            let cid = uuidv7();
            l.contests.insert(
                cid.clone(),
                json!({"id":cid,"name":s(b.get("name")),"kind":kind,"valid":true}),
            );
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","ledger_tx_id":cid,"contest_id":cid}),
                &[],
            );
        }
        "DefineParty" => {
            if seat != "gov" {
                err(stream, 403, "gov_required", "election definition needs the government seat");
                return;
            }
            let name = s(b.get("name"));
            let mut abbr = s(b.get("abbreviation"));
            if abbr.is_empty() {
                abbr = s(b.get("Abbreviation"));
            }
            if name.is_empty() {
                err(stream, 400, "missing_field", "body.name required");
                return;
            }
            if abbr.is_empty() {
                err(stream, 400, "missing_field", "body.abbreviation required");
                return;
            }
            let clash = l.parties.values().any(|p| {
                s(p.get("abbreviation")).eq_ignore_ascii_case(&abbr) && p.get("valid") == Some(&json!(true))
            });
            if clash {
                err(stream, 409, "duplicate_party", "abbreviation already in the catalog");
                return;
            }
            let pid = uuidv7();
            l.parties.insert(
                pid.clone(),
                json!({"id":pid,"abbreviation":abbr,"name":name,"valid":true}),
            );
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","ledger_tx_id":pid,"party_id":pid,"abbreviation":abbr,"name":name}),
                &[],
            );
        }
        "DefineReportingUnit" => {
            if seat != "gov" {
                err(stream, 403, "gov_required", "election definition needs the government seat");
                return;
            }
            let mut unit_type = s(b.get("Type"));
            if unit_type.is_empty() {
                unit_type = s(b.get("type"));
            }
            if !reporting_unit_type_ok(&unit_type) {
                err(stream, 400, "bad_kind", "Type must be an ElectionResults.ReportingUnitType");
                return;
            }
            let mut unit_name = s(b.get("name"));
            if unit_name.is_empty() {
                unit_name = s(b.get("Name"));
            }
            if unit_name.is_empty() {
                unit_name = s(b.get("Number"));
            }
            if unit_name.is_empty() {
                err(stream, 400, "missing_field", "body.name or Number required");
                return;
            }
            let rid = uuidv7();
            let doc = json!({"id":rid,"kind":"reporting_unit","valid":true,"@type":"ElectionResults.ReportingUnit","Type":unit_type,"Name":unit_name});
            l.nist.insert(rid.clone(), doc.clone());
            note(&mut l, "ZTE.DefineReportingUnit", &actor, doc);
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","ledger_tx_id":rid,"id":rid,"kind":"reporting_unit"}),
                &[],
            );
        }
        "RecordElectionEvent" => {
            let mut ev_type = s(b.get("Type"));
            if ev_type.is_empty() {
                ev_type = s(b.get("type"));
            }
            if ev_type.is_empty() {
                err(stream, 400, "missing_field", "body.Type required");
                return;
            }
            let eid = uuidv7();
            let desc = s(b.get("Description"));
            let mut doc = json!({"id":eid,"kind":"election_event","valid":true,"@type":"EventLogging.Event","Id":eid,"Type":ev_type,"Disposition":"success"});
            if !desc.is_empty() {
                doc["Description"] = json!(desc);
            }
            l.nist.insert(eid.clone(), doc.clone());
            note(&mut l, "ZTE.RecordElectionEvent", &actor, doc);
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","ledger_tx_id":eid,"id":eid,"event_id":eid,"kind":"election_event"}),
                &[],
            );
        }
        "CompensateCommand" => {
            if seat != "gov" {
                err(stream, 403, "gov_required", "CompensateCommand needs the government seat");
                return;
            }
            let tid = s(b.get("target_id"));
            let reason = s(b.get("reason"));
            if tid.is_empty() {
                err(stream, 400, "missing_field", "body.target_id required");
                return;
            }
            if reason.is_empty() {
                err(stream, 400, "missing_field", "body.reason required");
                return;
            }
            let Some(v) = l.voters.get_mut(&tid) else {
                err(stream, 404, "not_found", "target_id is not a voter record");
                return;
            };
            let already = !v.valid;
            let precinct = v.precinct.clone();
            v.valid = false;
            let cid = uuidv7();
            let comp = json!({
                "@type":"ZTE.Compensation","id":cid,"target_id":tid,"target_kind":"voter",
                "reason":reason,"actor_key_id":actor,"precinct_id":precinct,"already":already
            });
            l.compensations.push(comp);
            let out = json!({
                "accepted":true,"status":"accepted","ledger_tx_id":cid,
                "compensation_id":cid,"target_id":tid,"already":already
            });
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "IssueBallotSheet" => {
            if seat != "gov" {
                err(stream, 403, "gov_required", "election definition needs the government seat");
                return;
            }
            let mut pid = s(b.get("precinct_id"));
            if pid.is_empty() {
                pid = "official-preview".into();
            }
            if let Some(k) = l.keys.get(&actor) {
                if !in_scope(k, &pid) {
                    err(stream, 403, "out_of_scope", "this key is not enrolled for that precinct");
                    return;
                }
            }
            let code = uuidv7();
            write_json(
                stream,
                200,
                &json!({"accepted":true,"status":"accepted","ledger_tx_id":code,"printed_code":code}),
                &[],
            );
        }
        "LoadCanaryEnvelope" => {
            let precinct = s(b.get("precinct_id"));
            let hour = s(b.get("hour_window_start"));
            let slips = b.get("slip_ids").and_then(|x| x.as_array()).cloned().unwrap_or_default();
            if precinct.is_empty() || hour.is_empty() {
                err(stream, 400, "missing_field", "body.precinct_id and hour_window_start required");
                return;
            }
            if slips.is_empty() {
                err(stream, 400, "missing_field", "body.slip_ids must be a non-empty list");
                return;
            }
            let key = format!("{precinct}|{hour}");
            if l.envelopes.contains_key(&key) {
                err(stream, 409, "envelope_exists", "this hour is already stuffed; unused slips do not carry");
                return;
            }
            for x in &slips {
                l.slips.insert(format!("{}|{key}", s(Some(x))), false);
            }
            let n = slips.len();
            l.envelopes.insert(
                key,
                CanaryEnv {
                    stuffed: n,
                    remaining: n,
                },
            );
            let out = json!({"accepted":true,"ledger_tx_id":uuidv7(),"stuffed":n,"remaining":n});
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "RecordCanaryClaim" => {
            let precinct = s(b.get("precinct_id"));
            let hour = s(b.get("hour_window_start"));
            let slip = s(b.get("slip_id"));
            let coupon = s(b.get("coupon_c"));
            let printed = s(b.get("printed_code"));
            if precinct.is_empty() || hour.is_empty() || slip.is_empty() || coupon.is_empty() || printed.is_empty() {
                err(stream, 400, "missing_field", "coupon_c, printed_code, slip_id, precinct_id, hour_window_start required");
                return;
            }
            let key = format!("{precinct}|{hour}");
            if !l.envelopes.contains_key(&key) {
                err(stream, 409, "no_envelope", "LoadCanaryEnvelope first");
                return;
            }
            if l.envelopes[&key].remaining < 1 {
                err(stream, 409, "envelope_empty", "this hour is done");
                return;
            }
            let sk = format!("{slip}|{key}");
            match l.slips.get(&sk).copied() {
                None => {
                    err(stream, 409, "bad_slip", "slip is not in this hour's envelope");
                    return;
                }
                Some(true) => {
                    err(stream, 409, "slip_used", "that slip is already claimed");
                    return;
                }
                Some(false) => {}
            }
            let csha = coupon_sha(&coupon);
            let bind = bind_sha(&coupon, &printed);
            if l.claims.values().any(|c| s(c.get("coupon_sha256")) == csha || s(c.get("bind_sha256")) == bind) {
                err(stream, 409, "coupon_spent", "C is single-use");
                return;
            }
            let cid = uuidv7();
            l.slips.insert(sk, true);
            l.envelopes.get_mut(&key).unwrap().remaining -= 1;
            l.claims.insert(
                cid.clone(),
                json!({"id":cid,"bind_sha256":bind,"coupon_sha256":csha,"claimed_at":utc_now()}),
            );
            let out = json!({"accepted":true,"ledger_tx_id":cid,"claim_id":cid,"bind_sha256":bind});
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "SubmitElectionDefinition" => {
            if seat != "gov" {
                err(stream, 403, "gov_required", "election definition needs the government seat");
                return;
            }
            let raw = match b.get("items").and_then(|x| x.as_array()) {
                Some(v) if !v.is_empty() => v.clone(),
                _ => {
                    err(stream, 400, "missing_field", "body.items required");
                    return;
                }
            };
            let saved_c = l.contests.clone();
            let saved_p = l.parties.clone();
            let saved_n = l.nist.clone();
            let saved_f = l.facts.clone();
            let mut extras: Vec<Value> = Vec::new();
            let mut known_c: std::collections::HashSet<String> = l
                .contests
                .iter()
                .filter(|(_, v)| v.get("valid") == Some(&json!(true)))
                .map(|(k, _)| k.clone())
                .collect();
            let restore = |l: &mut Ledger| {
                l.contests = saved_c.clone();
                l.parties = saved_p.clone();
                l.nist = saved_n.clone();
                l.facts = saved_f.clone();
            };
            let mut leaves: Vec<(String, Value)> = Vec::new();
            for it in &raw {
                let cmd = s(it.get("command"));
                let mut leaf = it.get("body").cloned().unwrap_or_else(|| json!({}));
                if cmd == "DefineContest" {
                    let cid = {
                        let existing = s(leaf.get("id"));
                        if existing.is_empty() { uuidv7() } else { existing }
                    };
                    if let Some(obj) = leaf.as_object_mut() {
                        obj.insert("id".into(), json!(cid));
                    }
                    let opts = leaf.get("options").cloned().unwrap_or_else(|| json!([]));
                    if let Some(obj) = leaf.as_object_mut() {
                        obj.remove("options");
                        obj.remove("style_precincts");
                    }
                    leaves.push((cmd, leaf));
                    if let Some(arr) = opts.as_array() {
                        for o in arr {
                            let mut ob = o.clone();
                            if let Some(obj) = ob.as_object_mut() {
                                obj.insert("contest_id".into(), json!(cid));
                            }
                            leaves.push(("DefineOption".into(), ob));
                        }
                    }
                    continue;
                }
                leaves.push((cmd, leaf));
            }
            let mut failed = false;
            for (cmd, leaf) in leaves {
                if failed {
                    break;
                }
                match cmd.as_str() {
                    "DefineContest" => {
                        let kind = s(leaf.get("kind"));
                        if !contest_kind_ok(&kind) {
                            restore(&mut l);
                            err(stream, 400, "bad_kind", "kind must be a NIST contest class ZTE serves");
                            failed = true;
                            continue;
                        }
                        if kind == "candidate_office" && s(leaf.get("name")).is_empty() {
                            restore(&mut l);
                            err(stream, 400, "missing_field", "body.name required");
                            failed = true;
                            continue;
                        }
                        let cid = {
                            let existing = s(leaf.get("id"));
                            if existing.is_empty() { uuidv7() } else { existing }
                        };
                        l.contests.insert(
                            cid.clone(),
                            json!({"id":cid,"name":s(leaf.get("name")),"kind":kind,"valid":true,"options":[]}),
                        );
                        known_c.insert(cid.clone());
                        extras.push(json!({"command":"DefineContest","contest_id":cid}));
                    }
                    "DefineParty" => {
                        let name = s(leaf.get("name"));
                        let mut abbr = s(leaf.get("abbreviation"));
                        if abbr.is_empty() {
                            abbr = s(leaf.get("Abbreviation"));
                        }
                        if name.is_empty() || abbr.is_empty() {
                            restore(&mut l);
                            err(stream, 400, "missing_field", "body.name and abbreviation required");
                            failed = true;
                            continue;
                        }
                        let pid = uuidv7();
                        l.parties.insert(
                            pid.clone(),
                            json!({"id":pid,"abbreviation":abbr,"name":name,"valid":true}),
                        );
                        extras.push(json!({"command":"DefineParty","party_id":pid}));
                    }
                    "DefineOption" => {
                        let cid = s(leaf.get("contest_id"));
                        if !known_c.contains(&cid) {
                            restore(&mut l);
                            err(stream, 400, "no_contest", "contest_id is not an accepted contest");
                            failed = true;
                            continue;
                        }
                        extras.push(json!({"command":"DefineOption","contest_id":cid}));
                    }
                    "AssignStyleContest" => {
                        let cid = s(leaf.get("contest_id"));
                        if !known_c.contains(&cid) {
                            restore(&mut l);
                            err(stream, 400, "no_contest", "contest_id is not an accepted contest");
                            failed = true;
                            continue;
                        }
                        extras.push(json!({"command":"AssignStyleContest","contest_id":cid}));
                    }
                    "DefineReportingUnit" => {
                        extras.push(json!({"command":"DefineReportingUnit"}));
                    }
                    _ => {
                        restore(&mut l);
                        err(stream, 400, "unknown_graph_command", "not a definition leaf");
                        failed = true;
                    }
                }
            }
            if failed {
                return;
            }
            let tx = uuidv7();
            let out = json!({
                "accepted":true,"status":"accepted","ledger_tx_id":tx,
                "item_count":extras.len(),"items":extras
            });
            if !idem.is_empty() {
                l.idem.insert(idem, out.clone());
            }
            write_json(stream, 200, &out, &[]);
        }
        "NoteImageCommitment" => {
            let printed = s(b.get("printed_code"));
            if printed.is_empty() {
                err(stream, 400, "missing_field", "body.printed_code required");
                return;
            }
            l.committed_u.insert(printed.clone(), true);
            write_json(
                stream,
                200,
                &json!({"accepted":true,"ledger_tx_id":uuidv7(),"printed_code":printed}),
                &[],
            );
        }
        _ => err(stream, 404, "unknown_command", &format!("no handler for {name}")),
    }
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

fn query(stream: &mut TcpStream, led: &Mutex<Ledger>, name: &str, qs: &str, actor: Option<String>) {
    let q = qmap(qs);
    let as_of = utc_now();
    let mut l = led.lock().unwrap();
    refresh_revoked(&mut l);
    match name {
        "LastNameFrequencies" => {
            let mut counts: HashMap<String, i64> = HashMap::new();
            for v in l.voters.values() {
                if v.valid {
                    *counts.entry(v.family.clone()).or_insert(0) += 1;
                }
            }
            let mut keys: Vec<_> = counts.keys().cloned().collect();
            keys.sort();
            let rows: Vec<Value> = keys
                .into_iter()
                .map(|k| json!({"lastname":k,"count":counts[&k]}))
                .collect();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.LastNameFrequencyReport","as_of":as_of,"rows":rows}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "FirstNameFrequencies" => {
            let mut counts: HashMap<String, i64> = HashMap::new();
            for v in l.voters.values() {
                if v.valid {
                    *counts.entry(v.given.clone()).or_insert(0) += 1;
                }
            }
            let mut keys: Vec<_> = counts.keys().cloned().collect();
            keys.sort();
            let rows: Vec<Value> = keys
                .into_iter()
                .map(|k| json!({"firstname":k,"count":counts[&k]}))
                .collect();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.FirstNameFrequencyReport","as_of":as_of,"rows":rows}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "PublicAggregates" => {
            let active = l.voters.values().filter(|v| v.valid).count();
            let removed = l.voters.values().filter(|v| !v.valid).count();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.PublicAggregates","active_count":active,"removed_count":removed,"cutoff_at":l.cutoff}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "ProofingReports" => {
            if actor.as_deref().unwrap_or("").trim().is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.ProofingReports","report_count":0,"reports":[]}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "SystemIdentification" => {
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{
                    "@type":"ZTE.SystemIdentification",
                    "product":"ZTE",
                    "product_name":"Zero-Trust Election",
                    "service":"registration",
                    "runtime":"rust",
                    "ledger":"memory",
                    "fabric_version":null,
                    "counters": occupancy_counters(),
                    "style_hashes":[]
                }}),
                &[("Cache-Control", "no-store")],
            );
        }
        "SignedHashValidation" => {
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body": signed_hash_body()}),
                &[("Cache-Control", "no-store")],
            );
        }
        "PersonalStatus" => {
            let id = q.get("id").cloned().unwrap_or_default();
            if id.is_empty() {
                err(stream, 400, "missing_id", "id query required");
                return;
            }
            let Some(v) = l.voters.get(&id) else {
                err(stream, 404, "not_found", "no such voter");
                return;
            };
            let (kind, note) = if v.valid {
                ("participation", "registered")
            } else {
                ("provisional", "soft-deleted")
            };
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.PersonalViewAck","kind":kind,"at":v.created_at,"note":note}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "HardwareKey" => {
            let actor = actor.unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let id = q.get("id").cloned().unwrap_or_default();
            if id.is_empty() {
                err(stream, 400, "missing_id", "query id is the key_id");
                return;
            }
            match l.keys.get(&id) {
                Some(k) => write_json(
                    stream,
                    200,
                    &json!({"as_of":as_of,"body":vouch::query_key(&id, k)}),
                    &[("Cache-Control", "no-store")],
                ),
                None => err(stream, 404, "unknown_key", &id),
            }
        }
        "ListHardwareKeys" => {
            let actor = actor.unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let rows: Vec<Value> = l
                .keys
                .iter()
                .map(|(id, k)| vouch::pack_key(id, k))
                .collect();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.HardwareKeyList","keys":rows}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "Compensation" => {
            let actor = actor.unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let id = q.get("id").cloned().unwrap_or_default();
            if !id.is_empty() {
                match l.compensations.iter().find(|c| s(c.get("id")) == id) {
                    Some(c) => write_json(
                        stream,
                        200,
                        &json!({"as_of":as_of,"body":c}),
                        &[("Cache-Control", "no-store")],
                    ),
                    None => err(stream, 404, "not_found", "no such compensation"),
                }
                return;
            }
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.CompensationList","compensations":l.compensations}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "OfficialVoterRecord" => {
            let actor = actor.unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let id = q.get("id").cloned().unwrap_or_default();
            if id.is_empty() {
                err(stream, 400, "missing_id", "id query required");
                return;
            }
            let Some(v) = l.voters.get(&id) else {
                err(stream, 404, "not_found", "no such voter");
                return;
            };
            let mut rec = json!({
                "@type":"ZTE.OfficialVoterRecord","id":v.id,"given_name":v.given,
                "family_name":v.family,"precinct_id":v.precinct,"valid":v.valid,
                "created_at":v.created_at
            });
            if let Some(obj) = rec.as_object_mut() {
                for (k, val) in &v.extra {
                    if k != "@type" {
                        obj.entry(k.clone()).or_insert(val.clone());
                    }
                }
            }
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":rec}),
                &[("Cache-Control", "no-store")],
            );
        }
        "PrecinctMirror" => {
            let precinct = q.get("precinct_id").cloned().unwrap_or_default();
            if precinct.is_empty() {
                err(stream, 400, "missing_precinct", "precinct_id query required");
                return;
            }
            let src = if l.cutoff.is_some() { &l.frozen } else { &l.voters };
            let voters: Vec<Value> = src
                .values()
                .filter(|v| v.precinct == precinct)
                .map(|v| json!({"id":v.id,"given_name":v.given,"family_name":v.family,"valid":v.valid,"created_at":v.created_at}))
                .collect();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.PrecinctMirror","precinct_id":precinct,"cutoff_at":l.cutoff,"voters":voters}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "CommandMatrix" => {
            let actor = actor.unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":matrix::query_body()}),
                &[("Cache-Control", "no-store")],
            );
        }
        "ListPendingProposals" => {
            let actor = actor.unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let mut items = Vec::new();
            let (need, total) = matrix::policy_mn();
            for (id, p) in &l.proposals {
                if p.status != "pending" {
                    continue;
                }
                let seats: Vec<String> = p.sigs.keys().cloned().collect();
                items.push(json!({
                    "id":id,"command_name":p.command,"status":p.status,
                    "signatures":p.sigs.len(),"signed_seat_ids":seats,"m":need,"n":total
                }));
            }
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.PendingProposalList","proposals":items}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "ListContests" => {
            let actor = actor.clone().unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let rows: Vec<Value> = l.contests.values().cloned().collect();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.ContestList","contests":rows}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "ListParties" => {
            let actor = actor.clone().unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let rows: Vec<Value> = l.parties.values().cloned().collect();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.PartyList","parties":rows}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "ListReportingUnits" => {
            let actor = actor.clone().unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let items: Vec<Value> = l
                .nist
                .values()
                .filter(|n| s(n.get("kind")) == "reporting_unit")
                .cloned()
                .collect();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.ListReportingUnits","items":items}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "RecordHistory" => {
            let actor = actor.clone().unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let id = q.get("id").cloned().unwrap_or_default();
            if id.is_empty() {
                err(stream, 400, "missing_id", "id query is the record id");
                return;
            }
            let lines = history_lines(&l, &id);
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.RecordHistory","id":id,"lines":lines}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "ElectionEventLog" => {
            let actor = actor.clone().unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let events: Vec<Value> = l
                .nist
                .values()
                .filter(|n| s(n.get("kind")) == "election_event")
                .cloned()
                .collect();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"EventLogging.ElectionEventLog","events":events}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "NextPrintedCode" => {
            let actor = actor.clone().unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.PrintedCode","printed_code":uuidv7(),"uuid_version":4}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "Eligibility" => {
            let actor = actor.clone().unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            let id = q.get("id").cloned().unwrap_or_default();
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"VRI.VoterRecordsResponse","id":id}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "Aliveness" => {
            let actor = actor.unwrap_or_default();
            if seat_of(&l, &actor).is_empty() {
                err(stream, 401, "unknown_actor", "official query needs X-ZTE-Actor-Key-Id");
                return;
            }
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"VRI.VoterRecordsResponse","alive":true}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "CanaryEnvelopeStatus" => {
            let precinct = q.get("precinct_id").cloned().unwrap_or_default();
            let hour = q.get("hour_window_start").cloned().unwrap_or_default();
            if precinct.is_empty() || hour.is_empty() {
                err(stream, 400, "missing_field", "precinct_id and hour_window_start required");
                return;
            }
            let Some(env) = l.envelopes.get(&format!("{precinct}|{hour}")) else {
                err(stream, 404, "not_found", "no envelope this hour");
                return;
            };
            write_json(
                stream,
                200,
                &json!({"as_of":as_of,"body":{"@type":"ZTE.CanaryEnvelopeStatus","precinct_id":precinct,"hour_window_start":hour,"stuffed":env.stuffed,"remaining":env.remaining,"claimed":env.stuffed-env.remaining}}),
                &[("Cache-Control", "no-store")],
            );
        }
        "CanaryPage" => {
            let id = q.get("id").cloned().unwrap_or_default();
            if id.is_empty() {
                err(stream, 400, "missing_id", "id is checksum_id");
                return;
            }
            for c in l.claims.values() {
                if s(c.get("checksum_id")) == id && !s(c.get("revealed_at")).is_empty() {
                    write_json(
                        stream,
                        200,
                        &json!({"as_of":as_of,"body":{"@type":"ZTE.CanaryPage","checksum_id":id,"revealed_at":c.get("revealed_at")}}),
                        &[("Cache-Control", "no-store")],
                    );
                    return;
                }
            }
            err(stream, 404, "not_found", "no public canary page");
        }
        _ => err(stream, 404, "unknown_query", &format!("no handler for {name}")),
    }
}

fn contest_kind_ok(kind: &str) -> bool {
    matches!(
        kind,
        "candidate_office"
            | "initiative"
            | "proposition"
            | "retention"
            | "party"
            | "straight_party"
            | "party_preference"
            | "activation"
    )
}

fn reporting_unit_type_ok(t: &str) -> bool {
    matches!(
        t,
        "ballot-batch"
            | "ballot-style-area"
            | "borough"
            | "city"
            | "city-council"
            | "combined-precinct"
            | "congressional"
            | "country"
            | "county"
            | "county-council"
            | "drop-box"
            | "judicial"
            | "municipality"
            | "other"
            | "polling-place"
            | "precinct"
            | "school"
            | "special"
            | "split-precinct"
            | "state"
            | "state-house"
            | "state-senate"
            | "town"
            | "township"
            | "utility"
            | "village"
            | "vote-center"
            | "ward"
            | "water"
    )
}

fn main() {
    let listen = env::args()
        .position(|a| a == "-listen")
        .and_then(|i| env::args().nth(i + 1))
        .unwrap_or_else(|| "127.0.0.1:8000".into());
    let listener = TcpListener::bind(&listen).expect("bind");
    println!("READY {}", listener.local_addr().unwrap());
    let reg = Arc::new(zte_timer::Registry::new());
    let led = Arc::new(Mutex::new(new_ledger()));
    for stream in listener.incoming() {
        if let Ok(mut s) = stream {
            let led = led.clone();
            let reg = reg.clone();
            std::thread::spawn(move || handle(&mut s, &led, &reg));
        }
    }
}
