// 4.2 Time, order and unique ids
// Program "lamport" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 lamport.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Lamport clocks. Nobody looks at the wall. Everybody only counts.
use std::collections::HashMap;

fn main() {
    let story = [
        ("Asha", "writes the list", None),
        ("Chen", "makes tea", None),
        ("Asha", "sends the list", Some("list")),
        ("Bilal", "gets the list", Some("list")),
        ("Bilal", "goes shopping", None),
        ("Chen", "washes the cups", None),
        ("Bilal", "sends the bill", Some("bill")),
        ("Chen", "gets the bill", Some("bill")),
    ];
    let mut clock: HashMap<&str, u32> = HashMap::from([("Asha", 0), ("Bilal", 0), ("Chen", 0)]);
    let mut on_the_way: HashMap<&str, u32> = HashMap::new();
    let mut seen = Vec::new();
    for (who, what, letter) in story {
        let number = clock.entry(who).or_insert(0);
        if let Some(sent) = letter.and_then(|name| on_the_way.remove(name)) {
            *number = sent.max(*number); // receive: jump past the number on the letter
        }
        *number += 1; // every event counts one up
        if let Some(name) = letter
            && what.starts_with("sends")
        {
            on_the_way.insert(name, *number); // the letter carries the number
        }
        seen.push((*number, who, what));
    }

    for (number, who, what) in &seen {
        println!("{who:6} {number}  {what}");
    }
    println!();
    println!("one order for everybody, ties broken by name:");
    seen.sort();
    let order: Vec<String> = seen.iter().map(|(n, who, _)| format!("{n}{}", &who[..1])).collect();
    println!("{}", order.join(" / "));
}
