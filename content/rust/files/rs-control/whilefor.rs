// 3.2 Control flow: if, match and loops
// Example "whilefor" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut number = 3;
    while number != 0 {
        println!("{number}!");
        number -= 1;
    }
    println!("LIFTOFF!!!");

    let planets = ["Mercury", "Venus", "Earth"];
    for p in planets {
        println!("hello {p}");
    }
    for (i, p) in planets.iter().enumerate() {
        println!("{i}: {p}");
    }
    for n in (1..4).rev() {
        print!("{n} ");
    }
    println!();
    for n in (0..10).step_by(3) {
        print!("{n} ");
    }
    println!();
}
