//== starter
struct Counts {
    requests: f64,
    errors: f64,
}

/// The tests use this short way to write Counts.
fn counts(requests: u32, errors: u32) -> Counts {
    Counts { requests: requests.into(), errors: errors.into() }
}

fn judge(canary: Counts, control: Counts, enough: f64) -> &'static str {
    // your code here
    ""
}
//== solution
struct Counts {
    requests: f64,
    errors: f64,
}

/// The tests use this short way to write Counts.
fn counts(requests: u32, errors: u32) -> Counts {
    Counts { requests: requests.into(), errors: errors.into() }
}

fn judge(canary: Counts, control: Counts, enough: f64) -> &'static str {
    if canary.requests < enough {
        return "wait";
    }
    let expected = canary.requests * control.errors / control.requests;
    let too_many = canary.errors > expected + 3.0 * expected.sqrt() && canary.errors > expected + 2.0;
    if too_many { "back" } else { "go on" }
}
//== tests
judge(counts(100, 9), counts(2000, 10), 500.0)
judge(counts(1800, 20), counts(34200, 171), 500.0)
judge(counts(1800, 15), counts(34200, 171), 500.0)
judge(counts(1000, 2), counts(20000, 0), 500.0)
judge(counts(1000, 3), counts(20000, 0), 500.0)
