//== starter
use std::fmt;

struct Verdict {
    lost: Vec<u32>,
    invented: Vec<u32>,
    double: Vec<u32>,
}

impl fmt::Debug for Verdict {
    // writes the three lists for the tests
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{{lost: {:?}, invented: {:?}, double: {:?}}}", self.lost, self.invented, self.double)
    }
}

/// Each answer in the history is "ok", "refused" or "unknown".
fn examine(history: &[(u32, &str)], last: &[u32]) -> Verdict {
    // your code here
    Verdict { lost: vec![0], invented: vec![0], double: vec![0] }
}
//== solution
use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

struct Verdict {
    lost: Vec<u32>,
    invented: Vec<u32>,
    double: Vec<u32>,
}

impl fmt::Debug for Verdict {
    // writes the three lists for the tests
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{{lost: {:?}, invented: {:?}, double: {:?}}}", self.lost, self.invented, self.double)
    }
}

/// Each answer in the history is "ok", "refused" or "unknown".
fn examine(history: &[(u32, &str)], last: &[u32]) -> Verdict {
    let answers: BTreeMap<u32, &str> = history.iter().copied().collect();
    let there: BTreeSet<u32> = last.iter().copied().collect();
    let honest = |k: &u32| matches!(answers.get(k), Some(&("ok" | "unknown")));
    let times = |k: &u32| last.iter().filter(|x| *x == k).count();
    Verdict {
        lost: answers.iter().filter(|(k, a)| **a == "ok" && !there.contains(k)).map(|(k, _)| *k).collect(),
        invented: there.iter().filter(|k| !honest(k)).copied().collect(),
        double: there.iter().filter(|k| times(k) > 1).copied().collect(),
    }
}
//== tests
examine(&[(1, "ok"), (2, "unknown"), (3, "ok")], &[1, 3])
examine(&[(1, "ok"), (2, "unknown"), (3, "ok")], &[1, 2])
examine(&[(1, "refused"), (2, "ok")], &[1, 2, 2, 9])
examine(&[], &[])
