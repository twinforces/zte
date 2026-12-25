//! Oval fill from PNG. White empty + ellipse inset 6 matches Python kitchen fills.
use serde_json::{Map, Value};

const LETTER_W: i32 = 2550;
const LETTER_H: i32 = 3300;
const FILL_INSET: i32 = 6;
const EMPTY_WHITE: u8 = 255;

pub struct Gray {
    pub w: i32,
    pub h: i32,
    pub px: Vec<u8>,
}

fn luma(r: u8, g: u8, b: u8) -> u8 {
    ((299u32 * r as u32 + 587 * g as u32 + 114 * b as u32) / 1000) as u8
}

pub fn decode_gray(png: &[u8]) -> Option<Gray> {
    let decoder = png::Decoder::new(std::io::Cursor::new(png));
    let mut reader = decoder.read_info().ok()?;
    let mut buf = vec![0; reader.output_buffer_size()];
    let info = reader.next_frame(&mut buf).ok()?;
    let w = info.width as i32;
    let h = info.height as i32;
    let bytes = &buf[..info.buffer_size()];
    let px = match info.color_type {
        png::ColorType::Grayscale => {
            if info.bit_depth != png::BitDepth::Eight {
                return None;
            }
            bytes.to_vec()
        }
        png::ColorType::GrayscaleAlpha => bytes.chunks(2).map(|p| p[0]).collect(),
        png::ColorType::Rgb => bytes.chunks(3).map(|p| luma(p[0], p[1], p[2])).collect(),
        png::ColorType::Rgba => bytes.chunks(4).map(|p| luma(p[0], p[1], p[2])).collect(),
        png::ColorType::Indexed => return None,
    };
    Some(Gray { w, h, px })
}

fn luma_at(img: &Gray, x: i32, y: i32) -> u8 {
    if x < 0 || y < 0 || x >= img.w || y >= img.h {
        return EMPTY_WHITE;
    }
    img.px[(y * img.w + x) as usize]
}

fn page_y_off(img: &Gray, page: i32) -> i32 {
    if img.w == LETTER_W && img.h % LETTER_H == 0 && img.h >= LETTER_H {
        let n = img.h / LETTER_H;
        let p = page.clamp(1, n);
        (p - 1) * LETTER_H
    } else {
        0
    }
}

fn inside_inset_ellipse(px: i32, py: i32, w: i32, h: i32) -> bool {
    let x0 = FILL_INSET as f64;
    let y0 = FILL_INSET as f64;
    let x1 = (w - 1 - FILL_INSET) as f64;
    let y1 = (h - 1 - FILL_INSET) as f64;
    let rx = (x1 - x0) / 2.0;
    let ry = (y1 - y0) / 2.0;
    if rx <= 0.0 || ry <= 0.0 {
        return false;
    }
    let cx = (x0 + x1) / 2.0;
    let cy = (y0 + y1) / 2.0;
    let nx = (px as f64 + 0.5 - cx) / rx;
    let ny = (py as f64 + 0.5 - cy) / ry;
    nx * nx + ny * ny <= 1.0
}

pub fn as_i(v: Option<&Value>) -> i32 {
    match v {
        Some(Value::Number(n)) => n.as_f64().unwrap_or(0.0) as i32,
        Some(Value::String(s)) => s.parse().unwrap_or(0),
        _ => 0,
    }
}

pub fn as_f(v: Option<&Value>, fallback: f64) -> f64 {
    match v {
        Some(Value::Number(n)) => n.as_f64().unwrap_or(fallback),
        _ => fallback,
    }
}

fn as_s(v: Option<&Value>) -> String {
    match v {
        Some(Value::String(s)) => s.trim().to_string(),
        Some(other) if !other.is_null() => other.to_string().trim_matches('"').to_string(),
        _ => String::new(),
    }
}

fn region_fill(img: &Gray, y_off: i32, region: &Value) -> f64 {
    let x = as_i(region.get("x"));
    let y = as_i(region.get("y"));
    let w = as_i(region.get("width"));
    let h = as_i(region.get("height"));
    if w < 2 || h < 2 {
        return 0.0;
    }
    let mut area = 0i32;
    let mut ink = 0i32;
    for py in 0..h {
        for px in 0..w {
            if !inside_inset_ellipse(px, py, w, h) {
                continue;
            }
            area += 1;
            let sp = luma_at(img, x + px, y_off + y + py);
            if sp < EMPTY_WHITE.saturating_sub(24) || sp < 96 {
                ink += 1;
            }
        }
    }
    if area == 0 {
        return 0.0;
    }
    (ink as f64 / area as f64 * 10000.0).round() / 10000.0
}

pub fn option_fills(png: &[u8], book: &Value) -> Map<String, Value> {
    let mut out = Map::new();
    let Some(img) = decode_gray(png) else {
        return out;
    };
    let Some(faces) = book.get("faces").and_then(|f| f.as_array()) else {
        return out;
    };
    for face in faces {
        let mut page = as_i(face.get("page"));
        if page < 1 {
            page = 1;
        }
        let y_off = page_y_off(&img, page);
        let Some(regions) = face.get("selection_regions").and_then(|r| r.as_array()) else {
            continue;
        };
        for region in regions {
            let oid = as_s(region.get("option_id"));
            if oid.is_empty() {
                continue;
            }
            out.insert(oid, Value::from(region_fill(&img, y_off, region)));
        }
    }
    out
}

pub fn option_rows(book: &Value) -> Vec<Value> {
    let mut rows = Vec::new();
    let mut seen = std::collections::HashSet::new();
    let Some(faces) = book.get("faces").and_then(|f| f.as_array()) else {
        return rows;
    };
    for face in faces {
        let Some(regions) = face.get("selection_regions").and_then(|r| r.as_array()) else {
            continue;
        };
        for region in regions {
            let oid = as_s(region.get("option_id"));
            if oid.is_empty() || !seen.insert(oid.clone()) {
                continue;
            }
            rows.push(serde_json::json!({
                "option_id": oid,
                "contest_id": as_s(region.get("contest_id")),
            }));
        }
    }
    rows
}

pub fn vote_for_map(book: &Value, override_vf: Option<&Value>) -> Map<String, Value> {
    let mut vf = Map::new();
    for row in option_rows(book) {
        let cid = as_s(row.get("contest_id"));
        if !cid.is_empty() && !vf.contains_key(&cid) {
            vf.insert(cid, Value::from(1));
        }
    }
    if let Some(faces) = book.get("faces").and_then(|f| f.as_array()) {
        for face in faces {
            if let Some(boxes) = face.get("contest_boxes").and_then(|b| b.as_array()) {
                for box_ in boxes {
                    let cid = as_s(box_.get("contest_id"));
                    if !cid.is_empty() && !vf.contains_key(&cid) {
                        vf.insert(cid, Value::from(1));
                    }
                }
            }
        }
    }
    if let Some(Value::Object(m)) = override_vf {
        for (k, n) in m {
            if !k.is_empty() {
                vf.insert(k.clone(), Value::from(as_i(Some(n))));
            }
        }
    }
    vf
}

pub fn vote_variation_map(book: &Value) -> Map<String, Value> {
    let mut vv = Map::new();
    if let Some(faces) = book.get("faces").and_then(|f| f.as_array()) {
        for face in faces {
            if let Some(boxes) = face.get("contest_boxes").and_then(|b| b.as_array()) {
                for box_ in boxes {
                    let cid = as_s(box_.get("contest_id"));
                    if cid.is_empty() || vv.contains_key(&cid) {
                        continue;
                    }
                    let mut kind = as_s(box_.get("VoteVariation"));
                    if kind.is_empty() {
                        kind = "n-of-m".into();
                    }
                    vv.insert(cid, Value::String(kind));
                }
            }
        }
    }
    vv
}
