// 2.9 Advanced traits
// Example "dynok" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

// A trait with one method that would block dyn, fixed with `where Self: Sized`
trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> String;
    fn scaled(&self, k: f64) -> Self
    where
        Self: Sized;            // not in the vtable, so dyn Shape is still allowed
}

#[derive(Debug)]
struct Circle { r: f64 }
#[derive(Debug)]
struct Square { side: f64 }

impl Shape for Circle {
    fn area(&self) -> f64 { 3.14159 * self.r * self.r }
    fn name(&self) -> String { format!("circle r={}", self.r) }
    fn scaled(&self, k: f64) -> Self { Circle { r: self.r * k } }
}
impl Shape for Square {
    fn area(&self) -> f64 { self.side * self.side }
    fn name(&self) -> String { format!("square side={}", self.side) }
    fn scaled(&self, k: f64) -> Self { Square { side: self.side * k } }
}

fn main() {
    let shapes: Vec<Box<dyn Shape>> = vec![Box::new(Circle { r: 1.0 }), Box::new(Square { side: 2.0 })];
    for s in &shapes {
        println!("{:<15} area {:.2}", s.name(), s.area());
    }
    let big = Circle { r: 1.0 }.scaled(3.0);     // fine on a concrete type
    println!("{:?} area {:.2}", big, big.area());
    println!("size of &Circle: {} bytes, size of &dyn Shape: {} bytes",
        size_of::<&Circle>(), size_of::<&dyn Shape>());
}
