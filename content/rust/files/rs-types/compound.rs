// 2.2 Data types: numbers, chars, tuples and arrays
// Example "compound" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let student: (&str, u32, f64) = ("Asha", 14, 91.5);
    let (name, age, marks) = student;          // unpack
    println!("{name} is {age} and scored {marks}");
    println!("first item with .0: {}", student.0);

    let days = ["Mon", "Tue", "Wed", "Thu", "Fri"];
    let zeros = [0; 4];                        // [0, 0, 0, 0]
    println!("{} days, the third is {}", days.len(), days[2]);
    println!("{zeros:?}");
    let unit = ();                             // the empty tuple, called unit
    println!("unit looks like {unit:?}");
}
