//! Independent occupancy agreement. Does not classify marks. Does not average.

use serde::Deserialize;
use serde_json::{json, Value};
use std::io::{self, Read};

#[derive(Deserialize)]
struct Mark {
    option_id: String,
    state: String,
}

#[derive(Deserialize)]
struct Wire {
    #[serde(default)]
    ballot_id: String,
    #[serde(default)]
    marks: Vec<Mark>,
}

#[derive(Deserialize)]
struct Report {
    counter_id: String,
    #[serde(default)]
    wires: Vec<Wire>,
}

#[derive(Deserialize)]
struct Input {
    image_set_id: String,
    decided_at: String,
    reports: Vec<Report>,
}

fn fingerprint(wires: &[Wire]) -> String {
    let mut rows: Vec<(String, Vec<(String, String)>)> = wires
        .iter()
        .map(|w| {
            let mut marks: Vec<(String, String)> = w
                .marks
                .iter()
                .map(|m| (m.option_id.clone(), m.state.clone()))
                .collect();
            marks.sort();
            (w.ballot_id.clone(), marks)
        })
        .collect();
    rows.sort();
    serde_json::to_string(&rows).unwrap()
}

fn main() {
    let mut raw = String::new();
    io::stdin().read_to_string(&mut raw).expect("stdin");
    let input: Input = serde_json::from_str(&raw).expect("json");
    if input.reports.len() != 3 {
        eprintln!("agreement needs exactly three counters");
        std::process::exit(1);
    }
    let mut ids = Vec::new();
    let mut fps = Vec::new();
    for r in &input.reports {
        if r.counter_id.is_empty() || ids.contains(&r.counter_id) {
            eprintln!("counter_ids must be distinct");
            std::process::exit(1);
        }
        ids.push(r.counter_id.clone());
        fps.push(fingerprint(&r.wires));
    }
    let agreed = fps[0] == fps[1] && fps[1] == fps[2];
    let status = if agreed { "agreed" } else { "disagreed" };
    let mut out = json!({
        "agreement": {
            "@type": "ZTE.CounterAgreement",
            "image_set_id": input.image_set_id,
            "status": status,
            "counter_ids": ids,
            "decided_at": input.decided_at
        },
        "disagreement": Value::Null
    });
    if !agreed {
        out["disagreement"] = json!({
            "@type": "ZTE.CounterDisagreement",
            "image_set_id": input.image_set_id,
            "counter_ids": ids,
            "summary": "occupancy WireBallot marks differ; no silent average",
            "detected_at": input.decided_at
        });
    }
    println!("{}", serde_json::to_string(&out).unwrap());
}
