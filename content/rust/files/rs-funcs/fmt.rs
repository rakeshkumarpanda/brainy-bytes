// 3.1 Functions, statements and expressions
// Example "fmt" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let name = "Asha";
    let pi = 3.14159265;
    let items = vec![3, 1, 4];
    println!("{name} has {} items", items.len());
    println!("{:?}", items);             // Debug format
    println!("{:>8}|", name);            // right align in 8
    println!("{:<8}|", name);            // left align
    println!("{:^8}|", name);            // centre
    println!("{pi:.2}");                 // 2 decimals
    println!("{:08.3}", pi);             // width 8, zero padded
    println!("{:b} {:x} {:o}", 10, 255, 8);
    eprintln!("this line goes to standard error");
    let text = format!("{name}-{}", 42);
    println!("{text}");
}
