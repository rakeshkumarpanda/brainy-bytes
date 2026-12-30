//@note Python makes all orders of the four steps with itertools.permutations and throws out the impossible ones. Here a small function calls itself and builds only the possible ones: the next step is always the next one of A or the next one of B.
// Two customers change the same price. The program writes to the old store and then to the new one.
type Step = (&'static str, &'static str);

#[derive(Default)]
struct Store {
    old: Option<&'static str>,
    new: Option<&'static str>,
}

fn play(order: &[Step]) -> Store {
    let mut store = Store::default();
    for &(who, place) in order {
        if place == "old" {
            store.old = Some(who);
        } else {
            store.new = Some(who);
        }
    }
    store
}

/// All ways to mix the steps of two customers. Each of them keeps his own order.
fn mix(begun: &[Step], a: &[Step], b: &[Step]) -> Vec<Vec<Step>> {
    let mut all = vec![];
    if let [next, rest @ ..] = a {
        all.extend(mix(&[begun, &[*next]].concat(), rest, b));
    }
    if let [next, rest @ ..] = b {
        all.extend(mix(&[begun, &[*next]].concat(), a, rest));
    }
    if a.is_empty() && b.is_empty() {
        all.push(begun.to_vec());
    }
    all
}

fn main() {
    let word = |who: Option<&'static str>| who.unwrap_or("None");
    let orders = mix(&[], &[("A", "old"), ("A", "new")], &[("B", "old"), ("B", "new")]);
    let mut apart = 0;
    for order in &orders {
        let end = play(order);
        let same = end.old == end.new;
        if !same {
            apart += 1;
        }
        let steps: Vec<String> = order.iter().map(|(who, place)| format!("{who} {place}")).collect();
        let remark = if same { "" } else { "  DIFFERENT" };
        println!("{} -> old {}, new {} {remark}", steps.join(", "), word(end.old), word(end.new));
    }
    println!("{apart} of {} orders end apart, and nobody got an error", orders.len());

    let crash = play(&[("A", "old")]); // the program dies between its two writes
    println!("crash after the first write: {{old: {}, new: {}}}", word(crash.old), word(crash.new));

    let log = ["A", "B"]; // the old store writes its diary in its own order
    let mut copy = None;
    for who in log {
        copy = Some(who);
    }
    println!("copied from the diary: old {}, new {}", log[log.len() - 1], word(copy));
}
