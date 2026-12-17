//! Independent virtual shuffle. Same Fisher–Yates as Python.

use serde::Deserialize;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::io::{self, Read};

#[derive(Deserialize)]
struct Input {
    seed: String,
    counter_id: String,
    image_set_id: String,
    shuffled_at: String,
    items: Vec<Value>,
}

fn item_id(v: &Value) -> String {
    if let Some(s) = v.as_str() {
        return s.to_string();
    }
    if let Some(obj) = v.as_object() {
        for k in ["ballot_id", "png_sha256", "id"] {
            if let Some(s) = obj.get(k).and_then(|x| x.as_str()) {
                if !s.is_empty() {
                    return s.to_string();
                }
            }
        }
    }
    String::new()
}

fn permute(items: &[Value], seed: &str) -> Vec<Value> {
    let mut out = items.to_vec();
    let n = out.len();
    if n == 0 {
        return out;
    }
    for i in (1..n).rev() {
        let mut hasher = Sha256::new();
        hasher.update(format!("zte-count:{}:{}", seed, i).as_bytes());
        let digest = hasher.finalize();
        let mut buf = [0u8; 8];
        buf.copy_from_slice(&digest[..8]);
        let j = (u64::from_be_bytes(buf) % (i as u64 + 1)) as usize;
        out.swap(i, j);
    }
    out
}

fn canonical_sha(ids: &[String]) -> String {
    let raw = serde_json::to_vec(ids).unwrap();
    let mut hasher = Sha256::new();
    hasher.update(&raw);
    format!("{:x}", hasher.finalize())
}

fn main() {
    let mut raw = String::new();
    io::stdin().read_to_string(&mut raw).expect("stdin");
    let input: Input = serde_json::from_str(&raw).expect("json");
    let items = permute(&input.items, &input.seed);
    let ids: Vec<String> = items.iter().map(item_id).collect();
    let out = json!({
        "record": {
            "@type": "ZTE.VirtualShuffle",
            "image_set_id": input.image_set_id,
            "counter_id": input.counter_id,
            "seed": input.seed,
            "order": ids,
            "order_sha256": canonical_sha(&ids),
            "shuffled_at": input.shuffled_at
        },
        "items": items
    });
    println!("{}", serde_json::to_string(&out).unwrap());
}
