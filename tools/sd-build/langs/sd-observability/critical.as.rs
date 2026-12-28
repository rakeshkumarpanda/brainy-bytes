//== starter
use std::collections::HashMap;

/// id, parent, start and end
type Span = (&'static str, Option<&'static str>, i32, i32);

fn self_times(spans: &[Span]) -> HashMap<&'static str, i32> {
    // your code here
    HashMap::new()
}

/// Writes the times as text for the tests, in the order of the spans.
fn check(spans: &[Span]) -> String {
    let own = self_times(spans);
    let time = |id| own.get(id).copied().unwrap_or_default();
    let parts: Vec<String> = spans.iter().map(|(id, ..)| format!("{id}: {}", time(id))).collect();
    format!("{{{}}}", parts.join(", "))
}
//== solution
use std::collections::HashMap;

/// id, parent, start and end
type Span = (&'static str, Option<&'static str>, i32, i32);

fn self_times(spans: &[Span]) -> HashMap<&'static str, i32> {
    let mut own: HashMap<&str, i32> = spans.iter().map(|(id, _, start, end)| (*id, end - start)).collect();
    for (_, parent, start, end) in spans {
        if let Some(time) = parent.and_then(|parent| own.get_mut(parent)) {
            *time -= end - start;
        }
    }
    own
}

/// Writes the times as text for the tests, in the order of the spans.
fn check(spans: &[Span]) -> String {
    let own = self_times(spans);
    let time = |id| own.get(id).copied().unwrap_or_default();
    let parts: Vec<String> = spans.iter().map(|(id, ..)| format!("{id}: {}", time(id))).collect();
    format!("{{{}}}", parts.join(", "))
}
//== tests
check(&[("a", None, 0, 100)])
check(&[("a", None, 0, 100), ("b", Some("a"), 20, 80)])
check(&[("g", None, 0, 260), ("o", Some("g"), 20, 250), ("s", Some("o"), 50, 90), ("p", Some("o"), 90, 250)])
check(&[])
