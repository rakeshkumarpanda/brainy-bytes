// 1.3 Structs and methods
// Example "methods" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug)]
struct Rectangle {
    width: u32,
    height: u32,
}

impl Rectangle {
    fn area(&self) -> u32 {                     // borrows the rectangle
        self.width * self.height
    }

    fn can_hold(&self, other: &Rectangle) -> bool {
        self.width > other.width && self.height > other.height
    }

    fn grow(&mut self, by: u32) {              // changes it
        self.width += by;
        self.height += by;
    }

    fn square(size: u32) -> Self {             // associated function, no self
        Self { width: size, height: size }
    }
}

fn main() {
    let mut rect1 = Rectangle { width: 30, height: 50 };
    let rect2 = Rectangle { width: 10, height: 40 };
    let sq = Rectangle::square(3);

    println!("area of rect1 = {}", rect1.area());
    println!("rect1 can hold rect2? {}", rect1.can_hold(&rect2));
    println!("rect1 can hold the square? {}", rect1.can_hold(&sq));
    rect1.grow(5);
    println!("after grow: {rect1:?}, area {}", rect1.area());
}
