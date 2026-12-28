//! Same JSON as docs/contracts/command-matrix.json.

use serde_json::{json, Map, Value};
use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;
use std::sync::OnceLock;

struct Group {
    default: String,
    roles: HashMap<String, String>,
}

struct Loaded {
    m: i64,
    n: i64,
    sla: i64,
    roles: Vec<String>,
    officialdom: Vec<String>,
    aliases: HashMap<String, String>,
    legend: Value,
    role_origin: Value,
    index: HashMap<String, Group>,
}

static MATRIX: OnceLock<Loaded> = OnceLock::new();

pub(crate) fn repo_root() -> Option<PathBuf> {
    find_path().and_then(|p| p.parent()?.parent()?.parent().map(|x| x.to_path_buf()))
}

fn find_path() -> Option<PathBuf> {
    if let Ok(p) = std::env::var("ZTE_COMMAND_MATRIX") {
        return Some(PathBuf::from(p));
    }
    let mut starts = vec![];
    if let Ok(wd) = std::env::current_dir() {
        starts.push(wd);
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            starts.push(dir.to_path_buf());
        }
    }
    for start in starts {
        let mut dir = start;
        loop {
            let cand = dir.join("docs/contracts/command-matrix.json");
            if cand.is_file() {
                return Some(cand);
            }
            match dir.parent() {
                Some(p) if p != dir => dir = p.to_path_buf(),
                _ => break,
            }
        }
    }
    None
}

fn as_str(v: Option<&Value>) -> String {
    v.and_then(|x| x.as_str()).unwrap_or("").to_string()
}

fn load() -> Loaded {
    let path = find_path().expect("command-matrix.json");
    let raw = fs::read_to_string(path).expect("read command-matrix.json");
    let v: Value = serde_json::from_str(&raw).expect("parse command-matrix.json");
    let pol = v.get("endorsement_policy").cloned().unwrap_or(json!({}));
    let mut aliases = HashMap::new();
    if let Some(map) = v.get("role_aliases").and_then(|x| x.as_object()) {
        for (k, val) in map {
            aliases.insert(k.clone(), as_str(Some(val)));
        }
    }
    let roles: Vec<String> = v
        .get("roles")
        .and_then(|x| x.as_array())
        .map(|a| a.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect())
        .unwrap_or_default();
    let officialdom: Vec<String> = v
        .get("officialdom")
        .and_then(|x| x.as_array())
        .map(|a| a.iter().filter_map(|x| x.as_str().map(|s| s.to_string())).collect())
        .unwrap_or_default();
    let mut index = HashMap::new();
    if let Some(groups) = v.get("groups").and_then(|x| x.as_object()) {
        for g in groups.values() {
            let default = as_str(g.get("default"));
            let mut roles_map = HashMap::new();
            if let Some(rm) = g.get("roles").and_then(|x| x.as_object()) {
                for (k, val) in rm {
                    roles_map.insert(k.clone(), as_str(Some(val)));
                }
            }
            let group = Group {
                default: default.clone(),
                roles: roles_map,
            };
            if let Some(cmds) = g.get("commands").and_then(|x| x.as_array()) {
                for c in cmds {
                    if let Some(name) = c.as_str() {
                        index.insert(name.to_string(), Group {
                            default: group.default.clone(),
                            roles: group.roles.clone(),
                        });
                    }
                }
            }
        }
    }
    Loaded {
        m: pol.get("m").and_then(|x| x.as_i64()).unwrap_or(0),
        n: pol.get("n").and_then(|x| x.as_i64()).unwrap_or(0),
        sla: pol.get("pending_sla_seconds").and_then(|x| x.as_i64()).unwrap_or(0),
        roles,
        officialdom,
        aliases,
        legend: v.get("legend").cloned().unwrap_or(json!({})),
        role_origin: v.get("role_origin").cloned().unwrap_or(json!({})),
        index,
    }
}

fn loaded() -> &'static Loaded {
    MATRIX.get_or_init(load)
}

pub fn policy_mn() -> (i64, i64) {
    let p = loaded();
    if p.m < 1 {
        (3, 5)
    } else {
        (p.m, p.n)
    }
}

fn normalize_role(role: &str) -> String {
    let raw = if role.is_empty() { "official" } else { role };
    loaded()
        .aliases
        .get(raw)
        .cloned()
        .unwrap_or_else(|| raw.to_string())
}

fn in_officialdom(key: &str) -> bool {
    loaded().officialdom.iter().any(|r| r == key)
}

pub fn disposition(role: &str, command: &str) -> Option<String> {
    let g = loaded().index.get(command)?;
    let key = normalize_role(role);
    if let Some(cell) = g.roles.get(&key) {
        return Some(cell.clone());
    }
    if in_officialdom(&key) {
        if g.default.is_empty() {
            Some("refuse".into())
        } else {
            Some(g.default.clone())
        }
    } else {
        Some("refuse".into())
    }
}

pub fn role_refused(role: &str, command: &str) -> bool {
    matches!(disposition(role, command).as_deref(), Some("refuse"))
}

pub fn all_roles() -> Vec<String> {
    loaded().roles.clone()
}

pub fn commands_ceiling(role: &str) -> std::collections::HashSet<String> {
    loaded()
        .index
        .keys()
        .filter(|name| !matches!(disposition(role, name).as_deref(), Some("refuse") | None))
        .cloned()
        .collect()
}

pub fn query_body() -> Value {
    let loaded = loaded();
    let mut cells = Map::new();
    let mut emoji = Map::new();
    for name in loaded.index.keys() {
        let mut row = Map::new();
        let mut marks = Map::new();
        for role in &loaded.roles {
            let d = disposition(role, name).unwrap_or_else(|| "refuse".into());
            let mark = loaded
                .legend
                .get(&d)
                .and_then(|x| x.get("emoji"))
                .and_then(|x| x.as_str())
                .unwrap_or(&d)
                .to_string();
            row.insert(role.clone(), json!(d));
            marks.insert(role.clone(), json!(mark));
        }
        cells.insert(name.clone(), Value::Object(row));
        emoji.insert(name.clone(), Value::Object(marks));
    }
    json!({
        "@type": "ZTE.CommandMatrix",
        "endorsement_policy": {
            "@type": "ZTE.EndorsementPolicy",
            "m": loaded.m,
            "n": loaded.n,
            "pending_sla_seconds": loaded.sla
        },
        "legend": loaded.legend,
        "roles": loaded.roles,
        "officialdom": loaded.officialdom,
        "role_origin": loaded.role_origin,
        "cells": cells,
        "cells_emoji": emoji
    })
}
