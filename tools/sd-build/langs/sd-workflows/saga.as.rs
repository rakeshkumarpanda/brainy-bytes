//== starter
/// A step is a tuple of the name, ok and the tries of its undo. None means that there is no undo.
type Step = (&'static str, bool, Option<usize>);

fn saga(steps: &[Step]) -> Vec<String> {
    // your code here
    vec![]
}
//== solution
/// A step is a tuple of the name, ok and the tries of its undo. None means that there is no undo.
type Step = (&'static str, bool, Option<usize>);

fn saga(steps: &[Step]) -> Vec<String> {
    let mut calls = vec![];
    for (i, &(name, ok, _)) in steps.iter().enumerate() {
        calls.push(format!("do {name}"));
        if ok {
            continue;
        }
        for &(old, _, tries) in steps[..i].iter().rev() {
            match tries {
                Some(times) => calls.extend(vec![format!("undo {old}"); times]),
                None => calls.push(format!("person {old}")),
            }
        }
        return calls;
    }
    calls
}
//== tests
saga(&[("flight", true, Some(1)), ("hotel", true, Some(1))])
saga(&[("flight", true, Some(1)), ("hotel", true, Some(2)), ("car", false, Some(1))])
saga(&[("mail", true, None), ("car", false, Some(1))])
saga(&[("flight", false, Some(3)), ("hotel", true, Some(1))])
saga(&[])
saga(&[("a", true, Some(1)), ("b", true, None), ("c", true, Some(1)), ("d", false, None)])
