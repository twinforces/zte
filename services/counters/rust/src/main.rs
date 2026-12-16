//! Third CounterDriver slice: occupancy PNG → ZTE.WireBallot (Rust).
//! Median darkness inside an oval shrunk 7 px. Not C++ count, not Go mean,
//! not Python empty-style subtract.

use png::ColorType;
use serde::Deserialize;
use std::env;
use std::fs::File;
use std::io::BufReader;
use std::process;

#[derive(Deserialize)]
struct Geometry {
    regions: Vec<Region>,
}

#[derive(Deserialize)]
struct Region {
    option_id: String,
    x: i32,
    y: i32,
    width: i32,
    height: i32,
}

struct Luma {
    width: i32,
    height: i32,
    px: Vec<u8>,
}

fn luma_at(im: &Luma, x: i32, y: i32) -> u8 {
    if x < 0 || y < 0 || x >= im.width || y >= im.height {
        return 255;
    }
    im.px[(y * im.width + x) as usize]
}

fn load_png(path: &str) -> Result<Luma, String> {
    let f = File::open(path).map_err(|e| e.to_string())?;
    let decoder = png::Decoder::new(BufReader::new(f));
    let mut reader = decoder.read_info().map_err(|e| e.to_string())?;
    let mut buf = vec![0; reader.output_buffer_size()];
    let info = reader.next_frame(&mut buf).map_err(|e| e.to_string())?;
    if info.color_type != ColorType::Grayscale || info.bit_depth != png::BitDepth::Eight {
        return Err("PNG must be 8-bit grayscale".into());
    }
    buf.truncate(info.buffer_size());
    Ok(Luma {
        width: info.width as i32,
        height: info.height as i32,
        px: buf,
    })
}

/// Median of (255-luma)/255 inside the oval after shrinking each radius 7 px.
fn median_darkness(im: &Luma, r: &Region) -> f64 {
    let inset = 7.0;
    let rx = r.width as f64 / 2.0 - inset;
    let ry = r.height as f64 / 2.0 - inset;
    if rx < 1.0 || ry < 1.0 {
        return 0.0;
    }
    let cx = r.x as f64 + r.width as f64 / 2.0;
    let cy = r.y as f64 + r.height as f64 / 2.0;
    let mut samples: Vec<f64> = Vec::new();
    let x0 = r.x.max(0);
    let y0 = r.y.max(0);
    let x1 = (r.x + r.width).min(im.width);
    let y1 = (r.y + r.height).min(im.height);
    for y in y0..y1 {
        for x in x0..x1 {
            let nx = (x as f64 + 0.5 - cx) / rx;
            let ny = (y as f64 + 0.5 - cy) / ry;
            if nx * nx + ny * ny > 1.0 {
                continue;
            }
            samples.push((255.0 - luma_at(im, x, y) as f64) / 255.0);
        }
    }
    if samples.is_empty() {
        return 0.0;
    }
    samples.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let mid = samples.len() / 2;
    if samples.len() % 2 == 1 {
        samples[mid]
    } else {
        (samples[mid - 1] + samples[mid]) / 2.0
    }
}

fn arg_value<'a>(args: &'a [String], name: &str) -> Option<&'a str> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1).map(|s| s.as_str()))
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let png_path = arg_value(&args, "--png");
    let geo_path = arg_value(&args, "--geometry");
    let ballot_id = arg_value(&args, "--ballot-id");
    let threshold: f64 = arg_value(&args, "--threshold")
        .unwrap_or("0.10")
        .parse()
        .unwrap_or(0.10);
    let (Some(png_path), Some(geo_path), Some(ballot_id)) = (png_path, geo_path, ballot_id) else {
        eprintln!(
            "usage: zte-counter-rust --png FILE --geometry FILE --ballot-id ID [--threshold 0.10]"
        );
        process::exit(2);
    };
    let im = load_png(png_path).unwrap_or_else(|e| {
        eprintln!("{e}");
        process::exit(1);
    });
    let raw = std::fs::read_to_string(geo_path).unwrap_or_else(|e| {
        eprintln!("{e}");
        process::exit(1);
    });
    let geo: Geometry = serde_json::from_str(&raw).unwrap_or_else(|e| {
        eprintln!("{e}");
        process::exit(1);
    });
    if geo.regions.is_empty() {
        eprintln!("no selection regions");
        process::exit(1);
    }
    let mut marks: Vec<(String, String)> = geo
        .regions
        .iter()
        .map(|r| {
            let state = if median_darkness(&im, r) >= threshold {
                "mark"
            } else {
                "no_mark"
            };
            (r.option_id.clone(), state.to_string())
        })
        .collect();
    marks.sort_by(|a, b| a.0.cmp(&b.0));
    print!(
        "{{\n  \"@type\": \"ZTE.WireBallot\",\n  \"ballot_id\": {},\n  \"marks\": [\n",
        serde_json::to_string(ballot_id).unwrap()
    );
    for (i, (oid, state)) in marks.iter().enumerate() {
        print!(
            "    {{\"option_id\": {}, \"state\": {}}}",
            serde_json::to_string(oid).unwrap(),
            serde_json::to_string(state).unwrap()
        );
        if i + 1 < marks.len() {
            print!(",");
        }
        println!();
    }
    println!("  ]\n}}");
}
