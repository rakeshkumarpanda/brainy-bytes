// 2.8 Patterns in depth
// Example "ignore" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let numbers = (2, 4, 8, 16, 32);
    match numbers {
        (first, _, third, _, fifth) => println!("Some numbers: {first}, {third}, {fifth}"),
    }
    match numbers {
        (first, .., last) => println!("first {first}, last {last}"),
    }

    let mut setting_value = Some(5);
    let new_setting_value = Some(10);
    match (setting_value, new_setting_value) {
        (Some(_), Some(_)) => println!("Can't overwrite an existing customized value"),
        _ => setting_value = new_setting_value,
    }
    println!("setting is {setting_value:?}");

    let _unused = 42;                               // _name: no unused warning, still binds
    let s = Some(String::from("Hello!"));
    if let Some(_) = s {                            // _ alone does not move s
        println!("found a string");
    }
    println!("{s:?}");
}
