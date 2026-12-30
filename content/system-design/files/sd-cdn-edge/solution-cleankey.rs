// 2.3 CDNs and the edge
// Assignment: Build a clean cache key. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 solution-cleankey.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

#![allow(dead_code, unused)]
fn cache_key(path: &str, params: &[(&str, &str)], language: &str, allowed: &[&str]) -> String {
    let mut kept: Vec<String> = params
        .iter()
        .filter(|(name, _)| allowed.contains(name))
        .map(|(name, value)| format!("{name}={value}"))
        .collect();
    kept.sort();
    let mark = if kept.is_empty() { "" } else { "?" };
    let two: String = language.chars().take(2).collect::<String>().to_lowercase();
    let lang = if ["de", "fr", "en"].contains(&two.as_str()) { two.as_str() } else { "en" };
    format!("{path}{mark}{}|{lang}", kept.join("&"))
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
    match std::panic::catch_unwind(|| format!("{:?}", cache_key("/shoes", &[("size", "42"), ("utm", "mail"), ("color", "red")], "de-AT,de", &["size", "color"]))) {
        Ok(text) => report(r#"cache_key("/shoes", &[("size", "42"), ("utm", "mail"), ("color", "red")], "de-AT,de", &["size", "color"])"#, &text, r#""/shoes?color=red&size=42|de""#),
        Err(_) => report(r#"cache_key("/shoes", &[("size", "42"), ("utm", "mail"), ("color", "red")], "de-AT,de", &["size", "color"])"#, "a panic", r#""/shoes?color=red&size=42|de""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", cache_key("/shoes", &[("utm", "x")], "EN-us", &["size"]))) {
        Ok(text) => report(r#"cache_key("/shoes", &[("utm", "x")], "EN-us", &["size"])"#, &text, r#""/shoes|en""#),
        Err(_) => report(r#"cache_key("/shoes", &[("utm", "x")], "EN-us", &["size"])"#, "a panic", r#""/shoes|en""#),
    }
    match std::panic::catch_unwind(|| format!("{:?}", cache_key("/", &[], "ja", &[]))) {
        Ok(text) => report(r#"cache_key("/", &[], "ja", &[])"#, &text, r#""/|en""#),
        Err(_) => report(r#"cache_key("/", &[], "ja", &[])"#, "a panic", r#""/|en""#),
    }
}
