// 1.2 Install Rust and your first Cargo project
// Example "env" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    // facts the compiler knows about the computer it builds for
    println!("operating system: {}", std::env::consts::OS);
    println!("processor:        {}", std::env::consts::ARCH);
    println!("debug build:      {}", cfg!(debug_assertions));
    println!("pointer size:     {} bytes", std::mem::size_of::<usize>());
}
