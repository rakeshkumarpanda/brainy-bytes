// 8.8 Design video streaming and file sync
// Program "abr" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 abr.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Three players watch the same film over the same bad line. Each piece lasts 4 seconds.
const LINE: [f64; 11] = [7.0, 7.0, 5.0, 1.0, 1.0, 1.0, 7.0, 7.0, 1.0, 1.0, 7.0]; // megabit per second while piece number n is loading
const SIZES: [f64; 3] = [1.0, 2.5, 5.0]; // megabit for each second of film

type Player = fn(speed: f64, buffer: f64) -> f64;

fn stubborn(_speed: f64, _buffer: f64) -> f64 {
    5.0
}

fn by_speed(speed: f64, _buffer: f64) -> f64 {
    SIZES.into_iter().rfind(|size| *size <= 0.8 * speed).unwrap_or(SIZES[0])
}

fn by_buffer(_speed: f64, buffer: f64) -> f64 {
    if buffer < 8.0 {
        SIZES[0]
    } else if buffer < 14.0 {
        SIZES[1]
    } else {
        SIZES[2]
    }
}

fn watch(choose: Player) -> (f64, Vec<f64>) {
    let (mut buffer, mut speed, mut stop) = (0.0, 0.0, 0.0);
    let mut shown = Vec::new();
    for (n, line) in LINE.into_iter().enumerate() {
        let size = choose(speed, buffer);
        let load = 4.0 * size / line; // seconds until the piece is here
        if n > 0 {
            // the wait before the first picture is not counted
            stop += f64::max(0.0, load - buffer);
            buffer = f64::max(0.0, buffer - load);
        }
        buffer = f64::min(buffer + 4.0, 20.0);
        speed = line;
        shown.push(size);
    }
    (stop, shown)
}

fn main() {
    let players: [(&str, Player); 3] = [("stubborn", stubborn), ("by_speed", by_speed), ("by_buffer", by_buffer)];
    for (name, choose) in players {
        let (stop, shown) = watch(choose);
        let average = shown.iter().sum::<f64>() / shown.len() as f64;
        println!("{name:9} stands still {stop:4.1} s, average {average:.1} megabit");
        let shown: Vec<String> = shown.iter().map(f64::to_string).collect();
        println!("          {}", shown.join(" "));
    }
}
