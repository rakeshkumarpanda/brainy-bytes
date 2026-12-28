//== starter
fn cache_key(path: &str, params: &[(&str, &str)], language: &str, allowed: &[&str]) -> String {
    // your code here
    String::new()
}
//== solution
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
//== tests
cache_key("/shoes", &[("size", "42"), ("utm", "mail"), ("color", "red")], "de-AT,de", &["size", "color"])
cache_key("/shoes", &[("utm", "x")], "EN-us", &["size"])
cache_key("/", &[], "ja", &[])
