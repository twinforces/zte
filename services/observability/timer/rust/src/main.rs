use std::env;
use zte_timer::{error_rate, interpolated_quantile, meter_name, sanitize_actor, Meter};

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 {
        eprintln!("usage: zte-timer-rust quantile <q> <v1,v2,...> | ewma <marks> | meter <path> <method> | error-rate <errors> <entries> | actor <id>");
        std::process::exit(2);
    }
    match args[1].as_str() {
        "quantile" => {
            let q: f64 = args[2].parse().unwrap();
            let vals: Vec<i64> = args[3].split(',').filter_map(|s| s.parse().ok()).collect();
            println!("{}", interpolated_quantile(&vals, q));
        }
        "ewma" => {
            let n: i64 = args[2].parse().unwrap();
            let mut m = Meter::new();
            m.mark(n);
            m.tick();
            println!("{}", m.m1_rate());
        }
        "meter" => {
            println!("{}", meter_name(&args[2], &args[3]));
        }
        "error-rate" => {
            let errors: i64 = args[2].parse().unwrap();
            let entries: i64 = args[3].parse().unwrap();
            println!("{}", error_rate(errors, entries));
        }
        "actor" => {
            println!("{}", sanitize_actor(&args[2]));
        }
        _ => std::process::exit(2),
    }
}
