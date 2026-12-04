// 2.3 Traits: shared behaviour
// Example "dyn" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> String {
        String::from("shape")
    }
}

struct Circle(f64);
struct Square(f64);
struct Triangle(f64);

impl Shape for Circle {
    fn area(&self) -> f64 { 3.14 * self.0 * self.0 }
    fn name(&self) -> String { String::from("circle") }
}
impl Shape for Square {
    fn area(&self) -> f64 { self.0 * self.0 }
    fn name(&self) -> String { String::from("square") }
}
impl Shape for Triangle {
    fn area(&self) -> f64 { self.0 * self.0 / 2.0 }
}

fn main() {
    let shapes: Vec<Box<dyn Shape>> = vec![Box::new(Circle(2.0)), Box::new(Square(3.0)), Box::new(Triangle(4.0))];
    let mut total = 0.0;
    for s in &shapes {
        println!("{:>8}: {:.2}", s.name(), s.area());
        total += s.area();
    }
    println!("total area {total:.2}");
    println!("&dyn Shape is {} bytes, &Circle is {} bytes",
        std::mem::size_of::<&dyn Shape>(), std::mem::size_of::<&Circle>());
}
