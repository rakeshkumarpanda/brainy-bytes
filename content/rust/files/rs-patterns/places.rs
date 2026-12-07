// 2.8 Patterns in depth
// Example "places" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn print_coordinates(&(x, y): &(i32, i32)) {       // a pattern in a parameter
    println!("Current location: ({x}, {y})");
}

fn main() {
    let (a, b, c) = (1, 2, 3);                      // let takes a pattern
    println!("{a} {b} {c}");

    let favorite_color: Option<&str> = None;
    let is_tuesday = false;
    let age: Result<u8, _> = "34".parse();
    if let Some(color) = favorite_color {
        println!("Using your favorite color, {color}, as the background");
    } else if is_tuesday {
        println!("Tuesday is green day!");
    } else if let Ok(age) = age {
        if age > 30 { println!("Using purple as the background color"); }
        else { println!("Using orange as the background color"); }
    } else {
        println!("Using blue as the background color");
    }

    let mut stack = vec![1, 2, 3];
    while let Some(top) = stack.pop() {             // loop while the pattern fits
        print!("{top} ");
    }
    println!();

    for (index, value) in ['a', 'b', 'c'].iter().enumerate() {
        print!("{value} is at index {index}, ");
    }
    println!();
    print_coordinates(&(3, 5));
}
