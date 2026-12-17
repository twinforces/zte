//! Dropwizard-shaped Timer: Histogram plus Meter. Python is tests only.
use serde_json::{json, Value};
use std::cell::Cell;
use std::collections::HashMap;
use std::sync::Mutex;
use std::time::{Duration, Instant, SystemTime};

const SIZE: usize = 1028;
const ALPHA: f64 = 0.015;
const RESCALE: f64 = 3600.0;
const INTERVAL: f64 = 5.0;

thread_local! {
    static LAST_STATUS: Cell<u16> = const { Cell::new(200) };
}

pub fn set_status(status: u16) {
    LAST_STATUS.with(|c| c.set(status));
}

pub fn last_status() -> u16 {
    LAST_STATUS.with(|c| c.get())
}

pub fn interpolated_quantile(sorted: &[i64], q: f64) -> f64 {
    if !(0.0..=1.0).contains(&q) || q.is_nan() {
        return 0.0;
    }
    let n = sorted.len();
    if n == 0 {
        return 0.0;
    }
    if n == 1 {
        return sorted[0] as f64;
    }
    let pos = q * (n - 1) as f64;
    let lo = pos.floor() as usize;
    let mut hi = pos.ceil() as usize;
    if hi >= n {
        hi = n - 1;
    }
    if lo == hi {
        return sorted[lo] as f64;
    }
    let frac = pos - lo as f64;
    sorted[lo] as f64 + frac * (sorted[hi] as f64 - sorted[lo] as f64)
}

pub fn error_rate(errors: i64, entries: i64) -> f64 {
    if entries <= 0 {
        0.0
    } else {
        errors as f64 / entries as f64
    }
}

fn m1_alpha() -> f64 {
    1.0 - (-INTERVAL / 60.0 / 1.0).exp()
}
fn m5_alpha() -> f64 {
    1.0 - (-INTERVAL / 60.0 / 5.0).exp()
}
fn m15_alpha() -> f64 {
    1.0 - (-INTERVAL / 60.0 / 15.0).exp()
}

struct Ewma {
    alpha: f64,
    uncounted: i64,
    pub rate: f64,
    initialized: bool,
}

impl Ewma {
    fn new(alpha: f64) -> Self {
        Self {
            alpha,
            uncounted: 0,
            rate: 0.0,
            initialized: false,
        }
    }
    fn update(&mut self, n: i64) {
        self.uncounted += n;
    }
    fn tick(&mut self) {
        let count = self.uncounted;
        self.uncounted = 0;
        let instant = count as f64 / INTERVAL;
        if self.initialized {
            self.rate += self.alpha * (instant - self.rate);
        } else {
            self.rate = instant;
            self.initialized = true;
        }
    }
}

pub struct Meter {
    pub count: i64,
    start: Instant,
    last_tick: Instant,
    m1: Ewma,
    m5: Ewma,
    m15: Ewma,
}

impl Meter {
    pub fn new() -> Self {
        let now = Instant::now();
        Self {
            count: 0,
            start: now,
            last_tick: now,
            m1: Ewma::new(m1_alpha()),
            m5: Ewma::new(m5_alpha()),
            m15: Ewma::new(m15_alpha()),
        }
    }
    pub fn mark(&mut self, n: i64) {
        self.tick_if_necessary();
        self.count += n;
        self.m1.update(n);
        self.m5.update(n);
        self.m15.update(n);
    }
    pub fn tick(&mut self) {
        self.m1.tick();
        self.m5.tick();
        self.m15.tick();
        self.last_tick = Instant::now();
    }
    fn tick_if_necessary(&mut self) {
        let age = self.last_tick.elapsed().as_secs_f64();
        if age < INTERVAL {
            return;
        }
        let mut steps = (age / INTERVAL) as i32;
        self.last_tick += Duration::from_secs_f64(steps as f64 * INTERVAL);
        if steps > 1000 {
            steps = 1000;
        }
        for _ in 0..steps {
            self.m1.tick();
            self.m5.tick();
            self.m15.tick();
        }
    }
    pub fn mean_rate(&self) -> f64 {
        if self.count == 0 {
            return 0.0;
        }
        self.count as f64 / self.start.elapsed().as_secs_f64().max(1e-9)
    }
    pub fn m1_rate(&self) -> f64 {
        self.m1.rate
    }
    pub fn m5_rate(&self) -> f64 {
        self.m5.rate
    }
    pub fn m15_rate(&self) -> f64 {
        self.m15.rate
    }
}

struct Reservoir {
    values: HashMap<u64, i64>,
    count: usize,
    start: f64,
    last_scale: f64,
}

fn now_secs() -> f64 {
    SystemTime::now()
        .duration_since(SystemTime::UNIX_EPOCH)
        .unwrap()
        .as_secs_f64()
}

impl Reservoir {
    fn new() -> Self {
        let t = now_secs();
        Self {
            values: HashMap::new(),
            count: 0,
            start: t,
            last_scale: t,
        }
    }
    fn update(&mut self, value: i64) {
        self.rescale_if_needed();
        let weight = (ALPHA * (now_secs() - self.start)).exp();
        let mut u: f64 = (value as u64).wrapping_mul(0x9e3779b97f4a7c15).rotate_left(17) as f64
            / (u64::MAX as f64);
        if u <= 0.0 {
            u = 2.225e-308;
        }
        // mix in count so successive equal values still get distinct priorities
        u = ((u + self.count as f64 * 1e-9) % 1.0).max(2.225e-308);
        let priority = weight / u;
        self.count += 1;
        let key = priority.to_bits();
        if self.count <= SIZE || self.values.is_empty() {
            self.values.insert(key, value);
            return;
        }
        let first = self.values.keys().copied().min().unwrap();
        if first < key {
            self.values.remove(&first);
            self.values.insert(key, value);
        }
    }
    fn snapshot(&mut self) -> Vec<i64> {
        self.rescale_if_needed();
        self.values.values().copied().collect()
    }
    fn rescale_if_needed(&mut self) {
        let now = now_secs();
        if now - self.last_scale < RESCALE {
            return;
        }
        let old = self.start;
        self.start = now;
        self.last_scale = now;
        let factor = (-ALPHA * (self.start - old)).exp();
        if factor == 0.0 {
            self.values.clear();
            self.count = 0;
            return;
        }
        let mut scaled = HashMap::new();
        for (k, v) in self.values.drain() {
            let p = f64::from_bits(k) * factor;
            scaled.insert(p.to_bits(), v);
        }
        self.values = scaled;
        self.count = self.values.len();
    }
}

pub struct HistSnapshot {
    pub count: i64,
    pub min: i64,
    pub max: i64,
    pub mean: f64,
    pub p95: f64,
    pub p99: f64,
}

pub struct Histogram {
    res: Reservoir,
}

impl Histogram {
    pub fn new() -> Self {
        Self {
            res: Reservoir::new(),
        }
    }
    pub fn update(&mut self, value: i64) {
        self.res.update(value);
    }
    pub fn snapshot(&mut self) -> HistSnapshot {
        let mut vals = self.res.snapshot();
        vals.sort_unstable();
        if vals.is_empty() {
            return HistSnapshot {
                count: 0,
                min: 0,
                max: 0,
                mean: 0.0,
                p95: 0.0,
                p99: 0.0,
            };
        }
        let sum: i64 = vals.iter().sum();
        HistSnapshot {
            count: vals.len() as i64,
            min: vals[0],
            max: *vals.last().unwrap(),
            mean: sum as f64 / vals.len() as f64,
            p95: interpolated_quantile(&vals, 0.95),
            p99: interpolated_quantile(&vals, 0.99),
        }
    }
}

pub struct Timer {
    pub histogram: Histogram,
    pub meter: Meter,
}

impl Timer {
    pub fn new() -> Self {
        Self {
            histogram: Histogram::new(),
            meter: Meter::new(),
        }
    }
    pub fn update(&mut self, duration_ns: i64) {
        self.meter.mark(1);
        self.histogram.update(duration_ns);
    }
    pub fn snapshot(&mut self) -> Snapshot {
        self.meter.tick_if_necessary();
        let h = self.histogram.snapshot();
        Snapshot {
            count: self.meter.count,
            min: h.min,
            max: h.max,
            mean: h.mean,
            p95: h.p95,
            p99: h.p99,
            mean_rate: self.meter.mean_rate(),
            m1_rate: self.meter.m1_rate(),
            m5_rate: self.meter.m5_rate(),
            m15_rate: self.meter.m15_rate(),
        }
    }
}

#[derive(Clone, Copy)]
pub struct Snapshot {
    pub count: i64,
    pub min: i64,
    pub max: i64,
    pub mean: f64,
    pub p95: f64,
    pub p99: f64,
    pub mean_rate: f64,
    pub m1_rate: f64,
    pub m5_rate: f64,
    pub m15_rate: f64,
}

pub fn sanitize_actor(s: &str) -> String {
    let t = s.trim();
    if t.is_empty() || t.len() > 128 {
        return String::new();
    }
    if t.chars()
        .all(|c| c.is_ascii_alphanumeric() || c == '.' || c == '_' || c == '-')
    {
        t.to_string()
    } else {
        String::new()
    }
}

pub fn meter_name(path: &str, method: &str) -> String {
    let m = if method.is_empty() {
        "get".to_string()
    } else {
        method.to_ascii_lowercase()
    };
    let p = path.split('?').next().unwrap_or(path).trim_matches('/');
    let segs: Vec<&str> = p.split('/').filter(|s| !s.is_empty()).collect();
    let op = |s: &str| s.chars().next().map(|c| c.is_ascii_alphabetic()).unwrap_or(false)
        && s.chars().all(|c| c.is_ascii_alphanumeric());
    if segs.len() >= 2 && segs[0] == "commands" && op(segs[1]) {
        return format!("command.{}", segs[1]);
    }
    if segs.len() >= 2 && segs[0] == "queries" && op(segs[1]) {
        return format!("query.{}", segs[1]);
    }
    if let Some(first) = segs.first() {
        let alias = match *first {
            "health" => "health",
            "metrics" => "metrics",
            "objects" => "objects",
            "writein-crops" => "writein_crops",
            "preview" => "preview",
            "public" => "other",
            _ => "",
        };
        if !alias.is_empty() {
            return format!("{m}.{alias}");
        }
    }
    format!("{m}.other")
}

pub struct Registry {
    inner: Mutex<Inner>,
}

struct Inner {
    timers: HashMap<String, Timer>,
    success: HashMap<String, Meter>,
    errors: HashMap<String, Meter>,
    by_actor: HashMap<String, HashMap<String, Meter>>,
}

impl Registry {
    pub fn new() -> Self {
        Self {
            inner: Mutex::new(Inner {
                timers: HashMap::new(),
                success: HashMap::new(),
                errors: HashMap::new(),
                by_actor: HashMap::new(),
            }),
        }
    }
    pub fn observe(&self, name: &str, d: Duration, status: u16) {
        self.observe_actor(name, d, status, "");
    }
    pub fn observe_actor(&self, name: &str, d: Duration, status: u16, actor: &str) {
        let mut g = self.inner.lock().unwrap();
        {
            let t = g.timers.entry(name.to_string()).or_insert_with(Timer::new);
            t.update(d.as_nanos() as i64);
        }
        if status >= 400 {
            g.errors.entry(name.to_string()).or_insert_with(Meter::new).mark(1);
        } else {
            g.success.entry(name.to_string()).or_insert_with(Meter::new).mark(1);
        }
        if name.starts_with("command.") {
            let a = sanitize_actor(actor);
            if !a.is_empty() {
                g.by_actor
                    .entry(name.to_string())
                    .or_default()
                    .entry(a)
                    .or_insert_with(Meter::new)
                    .mark(1);
            }
        }
    }
    pub fn export(&self) -> Value {
        let mut g = self.inner.lock().unwrap();
        let mut meters = serde_json::Map::new();
        let names: Vec<String> = g.timers.keys().cloned().collect();
        for name in names {
            let snap = g.timers.get_mut(&name).unwrap().snapshot();
            let err_n = g.errors.get(&name).map(|m| m.count).unwrap_or(0);
            let ok_n = g.success.get(&name).map(|m| m.count).unwrap_or(0);
            let mut row = json!({
                "count":snap.count,"p95":snap.p95,"p99":snap.p99,
                "mean_rate":snap.mean_rate,"m1_rate":snap.m1_rate,
                "m5_rate":snap.m5_rate,"m15_rate":snap.m15_rate,
                "success":ok_n,"error":err_n,
                "error_rate":error_rate(err_n, snap.count)
            });
            if let Some(inner) = g.by_actor.get(&name) {
                if !inner.is_empty() {
                    let mut actors = serde_json::Map::new();
                    for (k, m) in inner {
                        actors.insert(k.clone(), json!({"count": m.count, "m1_rate": m.m1_rate()}));
                    }
                    row["by_actor"] = Value::Object(actors);
                }
            }
            meters.insert(name, row);
        }
        json!({"body":{"@type":"ZTE.TimerSnapshot","meters":meters}})
    }
}

pub struct Guard {
    reg: std::sync::Arc<Registry>,
    name: String,
    actor: String,
    start: Instant,
}

impl Guard {
    pub fn start(reg: std::sync::Arc<Registry>, path: &str, method: &str, actor: &str) -> Self {
        set_status(200);
        Self {
            reg,
            name: meter_name(path, method),
            actor: actor.to_string(),
            start: Instant::now(),
        }
    }
}

impl Drop for Guard {
    fn drop(&mut self) {
        self.reg
            .observe_actor(&self.name, self.start.elapsed(), last_status(), &self.actor);
    }
}
