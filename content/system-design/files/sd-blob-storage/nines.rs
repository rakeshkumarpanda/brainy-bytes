// 2.4 Object and blob storage
// Program "nines" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 nines.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How likely is it to lose one object in a year? All disks fail independently here, which is too kind.
const FAIL: f64 = 0.02; // 2 of 100 disks die in a year

/// In how many ways can k things be picked out of n?
fn choose(n: i32, k: i32) -> f64 {
    (1..=k).fold(1.0, |ways, i| ways * (n - k + i) as f64 / i as f64)
}

fn loss(pieces: i32, may_lose: i32, repair_hours: f64) -> f64 {
    let window = FAIL * repair_hours / 8760.0; // chance that one given disk dies during a repair
    let first = pieces as f64 * FAIL; // some disk of the group dies first
    first * choose(pieces - 1, may_lose) * window.powi(may_lose)
}

fn short(x: f64) -> String {
    let text = format!("{x:.0e}");
    match text.split_once("e-") {
        Some((digit, power)) => format!("{digit}e-{power:0>2}"),
        None => text,
    }
}

fn main() {
    let plans = [
        ("one copy", 1, 0, 1.0),
        ("two copies", 2, 1, 2.0),
        ("three copies", 3, 2, 3.0),
        ("4 + 2 pieces", 6, 2, 1.5),
        ("10 + 4 pieces", 14, 4, 1.4),
    ];
    println!("way to store     space  repair 1 day  repair 1 hour");
    for (name, pieces, may_lose, space) in plans {
        let (day, hour) = (loss(pieces, may_lose, 24.0), loss(pieces, may_lose, 1.0));
        let nines = -day.log10() as i32;
        println!("{name:16} {space:5.1}  {:>12}  {:>13}   about {nines} nines", short(day), short(hour));
    }
}
