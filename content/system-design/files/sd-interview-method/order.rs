// 1.5 The design interview method
// Program "order" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 order.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Scans of one parcel in the order in which they reach us. One comes twice, and one comes late.
use std::collections::HashMap;

fn main() {
    let arrivals = [
        ("e1", "08:00", "accepted in Pune"),
        ("e2", "14:10", "left Pune"),
        ("e4", "19:45", "out for delivery"),
        ("e4", "19:45", "out for delivery"), // the scanner got no answer and sent it again
        ("e5", "20:30", "delivered"),
        ("e3", "18:20", "arrived in Mumbai"), // this scanner had no network for two hours
    ];

    // The simple way: count every message and let the newest message win.
    let (mut count, mut status) = (0, "");
    for (_, _, text) in arrivals {
        count += 1;
        status = text;
    }
    println!("by arrival:   {count} scans, status: {status}");

    // The careful way: one row per event id, and the time of the scan decides.
    let mut rows = HashMap::new();
    let mut latest = ("", "");
    for (event_id, scanned_at, text) in arrivals {
        if rows.contains_key(event_id) {
            continue;
        }
        rows.insert(event_id, (scanned_at, text));
        latest = latest.max((scanned_at, text));
    }
    println!("by scan time: {} scans, status: {}", rows.len(), latest.1);
}
