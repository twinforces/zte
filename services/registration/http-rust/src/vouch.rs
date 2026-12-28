//! Named vouch: who said this key exists. Matrix is the ceiling; the vouch is the subset.

use crate::matrix;
use crate::HwKey;
use serde_json::Value;
use std::collections::HashSet;

pub struct VouchError {
    pub code: &'static str,
    pub message: String,
}

pub struct VouchResult {
    pub key_id: String,
    pub role: String,
    pub scope: String,
    pub email: String,
    pub vouched_by: String,
    pub may_enroll: Option<String>,
    pub may_commands: Option<String>,
}

pub fn parse_names(raw: Option<&Value>) -> Option<Vec<String>> {
    let v = raw?;
    if v.is_null() {
        return None;
    }
    if let Some(arr) = v.as_array() {
        return Some(
            arr.iter()
                .filter_map(|x| x.as_str())
                .map(|s| s.trim().to_string())
                .filter(|s| !s.is_empty())
                .collect(),
        );
    }
    let text = v.as_str().unwrap_or("").trim();
    if text.is_empty() {
        return None;
    }
    Some(
        text.split(',')
            .map(|p| p.trim().to_string())
            .filter(|p| !p.is_empty())
            .collect(),
    )
}

fn join_names(names: Option<Vec<String>>) -> Option<String> {
    names.map(|n| n.join(","))
}

fn parse_scope(raw: &str) -> String {
    let text = raw.trim();
    if text.is_empty() {
        "*".into()
    } else {
        text.into()
    }
}

pub fn scope_subset(child: &str, parent: &str) -> bool {
    let c = parse_scope(child);
    let p = parse_scope(parent);
    if p == "*" {
        return true;
    }
    if c == "*" {
        return false;
    }
    let allowed: HashSet<&str> = p.split(',').map(|x| x.trim()).filter(|x| !x.is_empty()).collect();
    let need: Vec<&str> = c.split(',').map(|x| x.trim()).filter(|x| !x.is_empty()).collect();
    !need.is_empty() && need.iter().all(|x| allowed.contains(x))
}

fn names_from_stored(raw: &Option<String>) -> Option<Vec<String>> {
    raw.as_ref().and_then(|s| {
        if s.trim().is_empty() {
            None
        } else {
            parse_names(Some(&Value::String(s.clone())))
        }
    })
}

fn effective_commands(role: &str, may_commands: Option<Vec<String>>) -> HashSet<String> {
    let ceiling = matrix::commands_ceiling(role);
    match may_commands {
        None => ceiling,
        Some(names) => names.into_iter().filter(|n| ceiling.contains(n)).collect(),
    }
}

pub fn is_gov_root(k: &HwKey) -> bool {
    k.seat == "gov" && k.vouched_by.as_ref().map(|s| s.trim().is_empty()).unwrap_or(true) && k.valid
}

fn enroll_roles_for(k: &HwKey) -> HashSet<String> {
    if !k.valid {
        return HashSet::new();
    }
    match names_from_stored(&k.may_enroll) {
        None => {
            if is_gov_root(k) {
                matrix::all_roles().into_iter().collect()
            } else {
                HashSet::new()
            }
        }
        Some(granted) => granted.into_iter().collect(),
    }
}

fn s(v: Option<&Value>) -> String {
    v.and_then(|x| x.as_str()).unwrap_or("").to_string()
}

pub fn check_vouch(actor_id: &str, actor: &HwKey, body: &Value) -> Result<VouchResult, VouchError> {
    if !actor.valid {
        return Err(VouchError {
            code: "unknown_actor",
            message: "actor_key_id is not an enrolled seat".into(),
        });
    }
    let child_id = s(body.get("key_id")).trim().to_string();
    if child_id.is_empty() {
        return Err(VouchError {
            code: "missing_field",
            message: "body.key_id required".into(),
        });
    }
    let mut role = s(body.get("role")).trim().to_string();
    if role.is_empty() {
        role = "official".into();
    }
    let scope = parse_scope(&s(body.get("precinct_scope")));
    let may_enroll = parse_names(body.get("may_enroll"));
    let may_commands = parse_names(body.get("may_commands"));
    let allowed = enroll_roles_for(actor);
    if !allowed.contains(&role) {
        return Err(VouchError {
            code: "cannot_enroll",
            message: format!("actor cannot vouch for role {role}"),
        });
    }
    if !scope_subset(&scope, &actor.scope) {
        return Err(VouchError {
            code: "scope_widen",
            message: "child precinct_scope must be a subset of the voucher".into(),
        });
    }
    let actor_cmds = effective_commands(&actor.role, names_from_stored(&actor.may_commands));
    let child_ceiling = matrix::commands_ceiling(&role);
    if let Some(ref cmds) = may_commands {
        if cmds.iter().any(|n| !actor_cmds.contains(n) || !child_ceiling.contains(n)) {
            return Err(VouchError {
                code: "command_widen",
                message: "may_commands must be a subset of voucher and role ceiling".into(),
            });
        }
    }
    if let Some(ref roles) = may_enroll {
        let actor_enroll = enroll_roles_for(actor);
        if roles.iter().any(|r| !actor_enroll.contains(r)) {
            return Err(VouchError {
                code: "enroll_widen",
                message: "may_enroll must be a subset of the voucher's may_enroll".into(),
            });
        }
        if roles.iter().any(|r| r == "official") && !is_gov_root(actor) {
            return Err(VouchError {
                code: "enroll_widen",
                message: "only the government root may delegate official enroll".into(),
            });
        }
    }
    Ok(VouchResult {
        key_id: child_id,
        role,
        scope,
        email: s(body.get("email")).trim().to_string(),
        vouched_by: actor_id.to_string(),
        may_enroll: join_names(may_enroll),
        may_commands: join_names(may_commands),
    })
}

pub fn command_granted(k: &HwKey, command: &str) -> bool {
    if !k.valid {
        return false;
    }
    effective_commands(&k.role, names_from_stored(&k.may_commands)).contains(command)
}

pub fn pack_key(id: &str, k: &HwKey) -> Value {
    serde_json::json!({
        "key_id": id,
        "seat_id": k.seat,
        "valid": k.valid,
        "precinct_scope": k.scope,
        "email": k.email,
        "role": k.role,
        "vouched_by": k.vouched_by,
        "may_enroll": k.may_enroll,
        "may_commands": k.may_commands,
    })
}

pub fn query_key(id: &str, k: &HwKey) -> Value {
    let mut m = pack_key(id, k);
    m["@type"] = Value::String("ZTE.HardwareKey".into());
    m
}
