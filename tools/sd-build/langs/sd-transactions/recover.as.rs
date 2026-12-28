//== starter
fn decide(states: &[&str], log: Option<&str>) -> &'static str {
    // your code here. log is None if the log is lost
    "wait"
}
//== solution
fn decide(states: &[&str], log: Option<&str>) -> &'static str {
    let yes = log == Some("commit") || states.contains(&"committed");
    let no = matches!(log, Some("abort" | "")) || states.contains(&"aborted") || states.contains(&"working");
    match (yes, no) {
        (true, true) => "broken",
        (true, false) => "commit",
        (false, true) => "abort",
        (false, false) => "wait",
    }
}
//== tests
decide(&["yes", "yes"], Some("commit"))
decide(&["yes", "yes"], Some(""))
decide(&["yes", "yes"], None)
decide(&["yes", "committed"], None)
decide(&["yes", "working"], None)
decide(&["yes", "aborted"], None)
decide(&["committed", "aborted"], None)
decide(&["committed", "yes"], Some(""))
decide(&["working", "yes"], Some("commit"))
