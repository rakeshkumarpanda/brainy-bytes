//== starter
fn decide(age: Option<u32>, soft: u32, hard: u32, lock_free: bool, db_ok: bool) -> &'static str {
    // your code here. age is None when there is no copy
    ""
}
//== solution
fn decide(age: Option<u32>, soft: u32, hard: u32, lock_free: bool, db_ok: bool) -> &'static str {
    match age {
        Some(age) if age < soft => "fresh",
        Some(age) if age < hard && lock_free && db_ok => "old and renew",
        Some(age) if age < hard => "old",
        _ if !db_ok => "error",
        _ if lock_free => "build",
        _ => "wait",
    }
}
//== tests
decide(Some(10), 60, 600, true, true)
decide(Some(90), 60, 600, true, true)
decide(Some(90), 60, 600, true, false)
decide(None, 60, 600, false, true)
decide(Some(700), 60, 600, true, false)
decide(Some(600), 60, 600, true, true)
