//== starter
/// Each event is (minute, kind, who).
fn seats(events: &[(u32, &str, &str)], length: u32) -> Vec<bool> {
    // your code here
    vec![]
}
//== solution
enum Seat<'a> {
    Free,
    Held { holder: &'a str, until: u32 },
    Sold,
}

/// Each event is (minute, kind, who).
fn seats(events: &[(u32, &str, &str)], length: u32) -> Vec<bool> {
    let mut seat = Seat::Free;
    let mut answers = Vec::new();
    for &(minute, kind, who) in events {
        let next = match (kind, &seat) {
            ("hold", Seat::Free) => Some(Seat::Held { holder: who, until: minute + length }),
            ("hold", Seat::Held { until, .. }) if minute >= *until => Some(Seat::Held { holder: who, until: minute + length }),
            ("pay", Seat::Held { holder, until }) if *holder == who && minute < *until => Some(Seat::Sold),
            _ => None,
        };
        answers.push(next.is_some());
        if let Some(next) = next {
            seat = next;
        }
    }
    answers
}
//== tests
seats(&[(0, "hold", "A"), (5, "hold", "B"), (8, "pay", "A"), (20, "hold", "B")], 10)
seats(&[(0, "hold", "A"), (10, "hold", "B"), (12, "pay", "A"), (13, "pay", "B")], 10)
seats(&[(0, "hold", "A"), (12, "pay", "A")], 10)
seats(&[], 10)
