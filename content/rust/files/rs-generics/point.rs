// 2.2 Generics: code for many types
// Example "point" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug)]
struct Point<T> {
    x: T,
    y: T,
}

impl<T> Point<T> {
    fn x(&self) -> &T {
        &self.x
    }
}

impl Point<f32> {                       // only for Point<f32>
    fn distance_from_origin(&self) -> f32 {
        (self.x.powi(2) + self.y.powi(2)).sqrt()
    }
}

#[derive(Debug)]
struct Pair<X1, Y1> {
    x: X1,
    y: Y1,
}

impl<X1, Y1> Pair<X1, Y1> {
    fn mixup<X2, Y2>(self, other: Pair<X2, Y2>) -> Pair<X1, Y2> {
        Pair { x: self.x, y: other.y }
    }
}

fn main() {
    let integer = Point { x: 5, y: 10 };
    let float = Point { x: 3.0_f32, y: 4.0 };
    println!("{integer:?} x = {}", integer.x());
    println!("{float:?} distance = {}", float.distance_from_origin());

    let p1 = Pair { x: 5, y: 10.4 };
    let p2 = Pair { x: "Hello", y: 'c' };
    println!("{:?}", p1.mixup(p2));
}
