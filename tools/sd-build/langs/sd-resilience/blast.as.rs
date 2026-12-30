//== starter
use std::collections::BTreeMap;
use std::fmt;

/// The three lists of the result.
#[derive(Default)]
struct Blast {
    down: Vec<&'static str>,
    part: Vec<&'static str>,
    fine: Vec<&'static str>,
}

impl fmt::Debug for Blast {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{{down: {:?}, part: {:?}, fine: {:?}}}", self.down, self.part, self.fine)
    }
}

/// A BTreeMap keeps the names in alphabetical order.
fn blast(hands: BTreeMap<&'static str, Vec<u32>>, bad: &str) -> Blast {
    // your code here
    Blast { fine: vec!["?"], ..Blast::default() }
}
//== solution
use std::collections::BTreeMap;
use std::fmt;

/// The three lists of the result.
#[derive(Default)]
struct Blast {
    down: Vec<&'static str>,
    part: Vec<&'static str>,
    fine: Vec<&'static str>,
}

impl fmt::Debug for Blast {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{{down: {:?}, part: {:?}, fine: {:?}}}", self.down, self.part, self.fine)
    }
}

/// A BTreeMap keeps the names in alphabetical order.
fn blast(hands: BTreeMap<&'static str, Vec<u32>>, bad: &str) -> Blast {
    let dead = &hands[bad];
    let mut out = Blast::default();
    for (&name, hand) in hands.iter().filter(|(name, _)| **name != bad) {
        let lost = hand.iter().filter(|server| dead.contains(server)).count();
        let kind = match lost {
            0 => &mut out.fine,
            _ if lost == hand.len() => &mut out.down,
            _ => &mut out.part,
        };
        kind.push(name);
    }
    out
}
//== tests
blast(BTreeMap::from([("a", vec![1, 4]), ("b", vec![1, 2]), ("c", vec![4, 1]), ("d", vec![5, 6])]), "a")
blast(BTreeMap::from([("a", vec![1, 2]), ("b", vec![1, 2]), ("c", vec![3, 4]), ("d", vec![3, 4])]), "c")
blast(BTreeMap::from([("a", vec![1])]), "a")
