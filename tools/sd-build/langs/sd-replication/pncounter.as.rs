//== starter
use std::collections::BTreeMap;

type Counts = BTreeMap<&'static str, i32>;
type State = (Counts, Counts); // plus and minus

fn change(state: &State, me: &'static str, n: i32) -> State {
    // your code here
    state.clone()
}

fn merge(a: &State, b: &State) -> State {
    // your code here
    a.clone()
}

fn value(state: &State) -> i32 {
    // your code here
    0
}
//== solution
use std::collections::BTreeMap;

type Counts = BTreeMap<&'static str, i32>;
type State = (Counts, Counts); // plus and minus

fn change(state: &State, me: &'static str, n: i32) -> State {
    let (mut plus, mut minus) = state.clone();
    let side = if n >= 0 { &mut plus } else { &mut minus };
    if n != 0 {
        *side.entry(me).or_insert(0) += n.abs();
    }
    (plus, minus)
}

fn larger(x: &Counts, y: &Counts) -> Counts {
    let mut all = x.clone();
    for (&device, &n) in y {
        let mine = all.entry(device).or_insert(0);
        *mine = n.max(*mine);
    }
    all
}

fn merge(a: &State, b: &State) -> State {
    (larger(&a.0, &b.0), larger(&a.1, &b.1))
}

fn value(state: &State) -> i32 {
    state.0.values().sum::<i32>() - state.1.values().sum::<i32>()
}
//== tests
value(&change(&State::default(), "a", 5))
value(&change(&change(&State::default(), "a", 5), "a", -7))
merge(&([("a", 5)].into(), [].into()), &([("a", 3), ("b", 2)].into(), [("a", 1)].into()))
value(&merge(&merge(&([("a", 5)].into(), [].into()), &([("b", 2)].into(), [("b", 1)].into())), &([("b", 2)].into(), [("b", 1)].into())))
{ let s: State = ([("a", 1)].into(), [].into()); change(&s, "a", 1); s }
