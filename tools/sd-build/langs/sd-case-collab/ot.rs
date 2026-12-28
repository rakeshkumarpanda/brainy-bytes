//@note A change is an enum, and match looks at both changes at once. The compiler makes sure that no pair is forgotten. Rust panics at a place behind the end of a text, so the function apply looks first. It has this name because use is a word of the language.
// Rewriting changes, and a test of every possible pair on a small text.
use Change::{Del, Ins, Nothing};

#[derive(Clone, Copy)]
enum Change {
    Ins(usize, char),
    Del(usize),
    Nothing,
}

fn apply(text: &str, change: Change) -> String {
    let mut text = text.to_string();
    match change {
        Ins(p, ch) => text.insert(p.min(text.len()), ch), // a place behind the end means the end
        Del(p) if p < text.len() => {
            text.remove(p);
        }
        _ => {}
    }
    text
}

/// mine was counted before other happened. Return a change that does the same afterwards.
fn rewrite(mine: Change, other: Change, other_first: bool) -> Change {
    match (mine, other) {
        (Nothing, _) | (_, Nothing) => mine,
        (Ins(p, ch), Ins(q, _)) if q < p || (q == p && other_first) => Ins(p + 1, ch),
        (Del(p), Ins(q, _)) if q <= p => Del(p + 1),
        (_, Ins(..)) => mine,
        (Ins(p, ch), Del(q)) if q < p => Ins(p - 1, ch),
        (Del(p), Del(q)) if q < p => Del(p - 1),
        (Del(p), Del(q)) if q == p => Nothing, // it is gone already
        (_, Del(_)) => mine,
    }
}

fn main() {
    let text = "abc";
    let mut changes: Vec<Change> = (0..=3).flat_map(|p| [Ins(p, 'X'), Ins(p, 'Y')]).collect();
    changes.extend((0..3).map(Del));

    let (mut plain, mut clever) = (0, 0);
    // a is the change of Asha, and b is the change of Ben at the same moment
    for &a in &changes {
        for &b in &changes {
            if apply(&apply(text, a), b) != apply(&apply(text, b), a) {
                plain += 1;
            }
            let at_asha = apply(&apply(text, a), rewrite(b, a, true));
            let at_ben = apply(&apply(text, b), rewrite(a, b, false));
            if at_asha != at_ben {
                clever += 1;
            }
        }
    }
    println!("{} pairs of changes", changes.len().pow(2));
    println!("screens differ without rewriting: {plain}");
    println!("screens differ with rewriting:    {clever}");
}
