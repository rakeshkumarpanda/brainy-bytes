//== starter
// writer, number, and what the author had seen of the others as pairs of writer and number
type Message = (&'static str, u32, &'static [(&'static str, u32)]);

fn deliver(messages: &[Message]) -> Vec<(&'static str, u32)> {
    // your code here
    messages.iter().map(|&(writer, number, _)| (writer, number)).collect()
}
//== solution
use std::collections::HashMap;

// writer, number, and what the author had seen of the others as pairs of writer and number
type Message = (&'static str, u32, &'static [(&'static str, u32)]);

fn is_free(&(writer, number, seen): &Message, shown: &HashMap<&str, u32>) -> bool {
    let count = |writer: &str| shown.get(writer).copied().unwrap_or(0);
    number == count(writer) + 1 && seen.iter().all(|&(w, n)| count(w) >= n)
}

fn deliver(messages: &[Message]) -> Vec<(&'static str, u32)> {
    let mut shown = HashMap::new(); // writer -> the last number that was shown
    let mut out = vec![];
    let mut waiting = vec![];
    for &message in messages {
        waiting.push(message);
        // one message can set free several others
        while let Some(at) = waiting.iter().position(|m| is_free(m, &shown)) {
            let (writer, number, _) = waiting.remove(at);
            shown.insert(writer, number);
            out.push((writer, number));
        }
    }
    out
}
//== tests
deliver(&[("asha", 1, &[]), ("bilal", 1, &[("asha", 2)]), ("asha", 2, &[])])
deliver(&[("asha", 2, &[]), ("chen", 1, &[]), ("asha", 1, &[])])
deliver(&[("asha", 1, &[]), ("asha", 1, &[]), ("asha", 2, &[])])
deliver(&[("c", 1, &[("b", 1)]), ("b", 1, &[("a", 1)]), ("a", 1, &[])])
deliver(&[("a", 2, &[]), ("b", 1, &[("a", 2)])])
