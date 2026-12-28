//== starter
/// plan is a list of pairs: the beginning of a path and the percentage.
fn route(path: &str, user: u32, plan: &[(&str, u32)]) -> &'static str {
    // path.starts_with(p) tells whether a beginning fits.
    ""
}
//== solution
fn route(path: &str, user: u32, plan: &[(&str, u32)]) -> &'static str {
    let longest = plan.iter().filter(|(p, _)| path.starts_with(p)).max_by_key(|(p, _)| p.len());
    match longest {
        Some((_, percent)) if user % 100 < *percent => "new",
        _ => "old",
    }
}
//== tests
route("/price/7", 105, &[("/price", 10)])
route("/price/7", 110, &[("/price", 10)])
route("/price/students", 5, &[("/price", 100), ("/price/students", 0)])
route("/basket", 5, &[("/price", 100)])
route("/basket", 99, &[("/", 100)])
