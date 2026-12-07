// 5.3 no_std and embedded Rust
// Example "traffic" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug, Clone, Copy, PartialEq)]
enum Light {
    Red,
    Green,
    Yellow,
}

impl Light {
    const fn seconds(self) -> u32 {
        match self {
            Light::Red => 30,
            Light::Green => 25,
            Light::Yellow => 5,
        }
    }
    const fn next(self) -> Light {
        match self {
            Light::Red => Light::Green,
            Light::Green => Light::Yellow,
            Light::Yellow => Light::Red,
        }
    }
}

fn main() {
    let mut light = Light::Red;
    let mut clock = 0;
    for _ in 0..4 {
        println!("t = {clock:>3}s  {light:?} for {}s", light.seconds());
        clock += light.seconds();
        light = light.next();
    }
    const CYCLE: u32 = Light::Red.seconds() + Light::Green.seconds() + Light::Yellow.seconds();
    println!("one full cycle takes {CYCLE}s (worked out by the compiler)");
}
