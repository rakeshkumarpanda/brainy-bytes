// 7.5 Several regions and disaster recovery
// Assignment: Choose the way back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-plan.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
/// The tests print the result with this.
fn show(way: Option<(u32, u32)>) -> String {
    way.map_or("None".to_string(), |pair| format!("{pair:?}"))
}

fn way_back(backups: &[u32], gap: Option<u32>, mistake: u32) -> Option<(u32, u32)> {
    let target = mistake - 1;
    let base = *backups.iter().filter(|b| **b <= target).max()?;
    match gap {
        Some(gap) if (base..target).contains(&gap) => Some((base, gap)),
        _ => Some((base, target)),
    }
}

fn report(call: &str, got: &str, want: &str) {
    if got == want {
        println!("PASS {call}");
    } else {
        println!("FAIL {call} should give {want}, it gave {got}");
    }
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    match std::panic::catch_unwind(|| format!("{:?}", show(way_back(&[0, 1440], None, 2000)))) {
        Ok(text) => report(r#"show(way_back(&[0, 1440], None, 2000))"#, &text, r#""(1440, 1999)""#),
        Err(_) => report(r#"show(way_back(&[0, 1440], None, 2000))"#, "a panic", r#""(1440, 1999)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(way_back(&[0, 1440], Some(1700), 2000)))) {
        Ok(text) => report(r#"show(way_back(&[0, 1440], Some(1700), 2000))"#, &text, r#""(1440, 1700)""#),
        Err(_) => report(r#"show(way_back(&[0, 1440], Some(1700), 2000))"#, "a panic", r#""(1440, 1700)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(way_back(&[0, 1440], Some(900), 2000)))) {
        Ok(text) => report(r#"show(way_back(&[0, 1440], Some(900), 2000))"#, &text, r#""(1440, 1999)""#),
        Err(_) => report(r#"show(way_back(&[0, 1440], Some(900), 2000))"#, "a panic", r#""(1440, 1999)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(way_back(&[0, 1440], None, 1440)))) {
        Ok(text) => report(r#"show(way_back(&[0, 1440], None, 1440))"#, &text, r#""(0, 1439)""#),
        Err(_) => report(r#"show(way_back(&[0, 1440], None, 1440))"#, "a panic", r#""(0, 1439)""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", show(way_back(&[500], None, 300)))) {
        Ok(text) => report(r#"show(way_back(&[500], None, 300))"#, &text, r#""None""#),
        Err(_) => report(r#"show(way_back(&[500], None, 300))"#, "a panic", r#""None""#),
    }
}
