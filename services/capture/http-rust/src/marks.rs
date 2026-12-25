//! Mark station classes from oval fills. Two-party occupancy is still a write.
use crate::fills::{as_f, as_i, option_rows};
use serde_json::{json, Map, Value};
use std::collections::HashMap;

const STATION_CLASSES: [&str; 4] = ["overvote", "undervote", "unreadable", "non-vote"];

fn is_marginal(fill: f64, threshold: f64, band: f64) -> bool {
    if fill <= 0.0 || fill >= 1.0 {
        return false;
    }
    (fill - threshold).abs() <= band
}

fn as_fill_map(v: Option<&Value>) -> HashMap<String, f64> {
    let mut out = HashMap::new();
    if let Some(Value::Object(m)) = v {
        for (k, n) in m {
            out.insert(k.clone(), as_f(Some(n), 0.0));
        }
    }
    out
}

fn s(v: Option<&Value>) -> String {
    match v {
        Some(Value::String(t)) => t.trim().to_string(),
        Some(Value::Null) | None => String::new(),
        Some(other) => other.to_string().trim_matches('"').to_string(),
    }
}

fn interpret_contest(fills: &[(String, f64)], vote_for: i32, threshold: f64) -> HashMap<String, String> {
    let eps = 0.5 * threshold;
    let mut states = HashMap::new();
    for (oid, _) in fills {
        states.insert(oid.clone(), "no_mark".into());
    }
    let mut above: Vec<(String, f64)> = fills
        .iter()
        .filter(|(_, f)| *f >= threshold)
        .cloned()
        .collect();
    if above.is_empty() {
        return states;
    }
    if vote_for != 1 {
        for (oid, _) in &above {
            states.insert(oid.clone(), "mark".into());
        }
        return states;
    }
    above.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
    let top = above[0].1;
    let tied: Vec<String> = above
        .iter()
        .filter(|(_, f)| top - f < eps)
        .map(|(oid, _)| oid.clone())
        .collect();
    if tied.len() > 1 {
        for oid in tied {
            states.insert(oid, "mark".into());
        }
        return states;
    }
    states.insert(above[0].0.clone(), "mark".into());
    states
}

fn classify_contests(
    fills: &HashMap<String, f64>,
    options: &[Value],
    vote_for: &Map<String, Value>,
    threshold: f64,
    band: f64,
    vote_variation: &Map<String, Value>,
) -> Vec<Value> {
    let mut by_contest: HashMap<String, Vec<String>> = HashMap::new();
    for opt in options {
        let oid = s(opt.get("option_id"));
        if oid.is_empty() {
            continue;
        }
        let mut cid = s(opt.get("contest_id"));
        if cid.is_empty() {
            cid = "_".into();
        }
        let list = by_contest.entry(cid).or_insert_with(Vec::new);
        if !list.contains(&oid) {
            list.push(oid);
        }
    }
    for oid in fills.keys() {
        if by_contest.values().any(|oids| oids.contains(oid)) {
            continue;
        }
        by_contest
            .entry("_".into())
            .or_insert_with(Vec::new)
            .push(oid.clone());
    }
    let mut cids: Vec<String> = by_contest.keys().cloned().collect();
    cids.sort();
    let mut contests = Vec::new();
    for cid in cids {
        let oids = by_contest.get(&cid).cloned().unwrap_or_default();
        let n = {
            let v = as_i(vote_for.get(&cid));
            if v == 0 {
                1
            } else {
                v
            }
        };
        let pairs: Vec<(String, f64)> = oids
            .iter()
            .map(|oid| (oid.clone(), *fills.get(oid).unwrap_or(&0.0)))
            .collect();
        let ranked = s(vote_variation.get(&cid)) == "rcv";
        let states = if ranked {
            let mut m = HashMap::new();
            for (oid, _) in &pairs {
                m.insert(oid.clone(), "no_mark".into());
            }
            m
        } else {
            interpret_contest(&pairs, n, threshold)
        };
        let n_mark = states.values().filter(|s| *s == "mark").count() as i32;
        let unread = ranked || pairs.iter().any(|(_, f)| is_marginal(*f, threshold, band));
        let contest_class = if unread {
            "unreadable"
        } else if n_mark > n {
            "overvote"
        } else if n_mark < n {
            "undervote"
        } else {
            "ok"
        };
        let mut ovals = Vec::new();
        for (oid, frac) in &pairs {
            let oval_class = if ranked || is_marginal(*frac, threshold, band) {
                "unreadable"
            } else if states.get(oid).map(|s| s.as_str()) == Some("mark") {
                if contest_class == "overvote" {
                    "overvote"
                } else {
                    "vote"
                }
            } else if *frac >= threshold {
                "non-vote"
            } else if *frac > 0.0 {
                "undervote"
            } else {
                "empty"
            };
            let contest_id: Value = if cid == "_" {
                Value::Null
            } else {
                Value::String(cid.clone())
            };
            ovals.push(json!({
                "option_id": oid,
                "contest_id": contest_id,
                "fill": (*frac * 10000.0).round() / 10000.0,
                "threshold": threshold,
                "class": oval_class,
            }));
        }
        let contest_id: Value = if cid == "_" {
            Value::Null
        } else {
            Value::String(cid.clone())
        };
        contests.push(json!({
            "contest_id": contest_id,
            "vote_for": n,
            "class": contest_class,
            "mark_count": n_mark,
            "ovals": ovals,
        }));
    }
    contests
}

fn station_classes(contests: &[Value]) -> Vec<String> {
    let mut found = std::collections::HashSet::new();
    for contest in contests {
        let cls = s(contest.get("class"));
        let ovals = contest
            .get("ovals")
            .and_then(|o| o.as_array())
            .cloned()
            .unwrap_or_default();
        if cls == "overvote" {
            found.insert("overvote");
        }
        if cls == "unreadable" {
            found.insert("unreadable");
        }
        if cls == "undervote"
            && ovals.iter().any(|o| as_f(o.get("fill"), 0.0) > 0.0)
        {
            found.insert("undervote");
        }
        if ovals.iter().any(|o| s(o.get("class")) == "non-vote") {
            found.insert("non-vote");
        }
    }
    STATION_CLASSES
        .iter()
        .filter(|c| found.contains(**c))
        .map(|c| (*c).to_string())
        .collect()
}

fn class_counts(sheets: &[Value]) -> Map<String, Value> {
    let mut counts = Map::new();
    for c in STATION_CLASSES {
        counts.insert(c.into(), Value::from(0));
    }
    for sheet in sheets {
        if let Some(classes) = sheet.get("classes").and_then(|c| c.as_array()) {
            for cls in classes {
                let key = s(Some(cls));
                if let Some(Value::Number(n)) = counts.get(&key) {
                    let v = n.as_i64().unwrap_or(0) + 1;
                    counts.insert(key, Value::from(v));
                }
            }
        }
    }
    counts
}

fn options_of(rec: &Value) -> Vec<Value> {
    rec.get("options")
        .and_then(|o| o.as_array())
        .cloned()
        .unwrap_or_else(|| option_rows(rec))
}

pub fn marginal_mark_queue(reviews: &std::collections::HashMap<String, Value>, band: f64) -> Value {
    let mut keys: Vec<&String> = reviews.keys().collect();
    keys.sort();
    let mut sheets = Vec::new();
    for key in keys {
        let rec = &reviews[key];
        let mut threshold = as_f(rec.get("mark_fill_threshold"), 0.10);
        if threshold <= 0.0 {
            threshold = 0.10;
        }
        let fills = as_fill_map(rec.get("fills"));
        let vf = rec
            .get("vote_for")
            .and_then(|v| v.as_object())
            .cloned()
            .unwrap_or_default();
        let vv = rec
            .get("vote_variation")
            .and_then(|v| v.as_object())
            .cloned()
            .unwrap_or_default();
        let contests = classify_contests(&fills, &options_of(rec), &vf, threshold, band, &vv);
        let classes = station_classes(&contests);
        let mut ovals = Vec::new();
        for contest in &contests {
            if let Some(arr) = contest.get("ovals").and_then(|o| o.as_array()) {
                for oval in arr {
                    if s(oval.get("class")) == "unreadable" {
                        ovals.push(oval.clone());
                    }
                }
            }
        }
        if classes.is_empty() {
            continue;
        }
        let fills_json: Map<String, Value> = fills
            .into_iter()
            .map(|(k, v)| (k, Value::from(v)))
            .collect();
        sheets.push(json!({
            "@type":"ZTE.MarginalMarkSheet",
            "printed_code": s(rec.get("printed_code")).if_empty(key),
            "oriented_png_sha256": rec.get("oriented_png_sha256"),
            "options": rec.get("options").cloned().unwrap_or(json!([])),
            "fills": fills_json,
            "mark_fill_threshold": threshold,
            "vote_for": rec.get("vote_for").cloned().unwrap_or(json!({})),
            "ovals": ovals,
            "contests": contests,
            "classes": classes,
            "status": if s(rec.get("status")).is_empty() { "open" } else { rec.get("status").and_then(|x| x.as_str()).unwrap_or("open") },
            "interpretations": rec.get("interpretations").cloned().unwrap_or(json!([])),
            "disagreement": rec.get("disagreement"),
        }));
    }
    json!({
        "@type":"ZTE.MarginalMarkQueue",
        "sheets": sheets,
        "sheet_count": sheets.len(),
        "class_counts": class_counts(&sheets),
    })
}

trait IfEmpty {
    fn if_empty(self, fallback: &str) -> String;
}

impl IfEmpty for String {
    fn if_empty(self, fallback: &str) -> String {
        if self.is_empty() {
            fallback.into()
        } else {
            self
        }
    }
}

pub fn close_contest_gallery(
    reviews: &std::collections::HashMap<String, Value>,
    contest_id: &str,
    band: f64,
) -> Value {
    let wanted = contest_id.trim();
    let mut seen: HashMap<String, i32> = HashMap::new();
    let mut ovals = Vec::new();
    let mut keys: Vec<&String> = reviews.keys().collect();
    keys.sort();
    for key in keys {
        let rec = &reviews[key];
        let mut threshold = as_f(rec.get("mark_fill_threshold"), 0.10);
        if threshold <= 0.0 {
            threshold = 0.10;
        }
        let fills = as_fill_map(rec.get("fills"));
        let vf = rec
            .get("vote_for")
            .and_then(|v| v.as_object())
            .cloned()
            .unwrap_or_default();
        let vv = rec
            .get("vote_variation")
            .and_then(|v| v.as_object())
            .cloned()
            .unwrap_or_default();
        let classified = classify_contests(&fills, &options_of(rec), &vf, threshold, band, &vv);
        for contest in classified {
            let cid = s(contest.get("contest_id"));
            if cid.is_empty() {
                continue;
            }
            if !seen.contains_key(&cid) {
                let n = as_i(contest.get("vote_for"));
                seen.insert(cid.clone(), if n == 0 { 1 } else { n });
            }
            if !wanted.is_empty() && cid != wanted {
                continue;
            }
            if let Some(arr) = contest.get("ovals").and_then(|o| o.as_array()) {
                for oval in arr {
                    ovals.push(json!({
                        "printed_code": s(rec.get("printed_code")).if_empty(key),
                        "oriented_png_sha256": rec.get("oriented_png_sha256"),
                        "contest_id": cid,
                        "option_id": oval.get("option_id"),
                        "fill": oval.get("fill"),
                        "class": oval.get("class"),
                        "threshold": oval.get("threshold"),
                    }));
                }
            }
        }
    }
    let mut contests: Vec<String> = seen.keys().cloned().collect();
    contests.sort();
    let vote_for = if wanted.is_empty() {
        Value::Null
    } else {
        seen.get(wanted).copied().map(Value::from).unwrap_or(Value::Null)
    };
    json!({
        "@type":"ZTE.CloseContestGallery",
        "contest_id": if wanted.is_empty() { Value::Null } else { Value::String(wanted.into()) },
        "vote_for": vote_for,
        "contests": contests,
        "ovals": ovals,
        "oval_count": ovals.len(),
    })
}
