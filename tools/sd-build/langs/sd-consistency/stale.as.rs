//== starter
type Op = (&'static str, u32, u32, u32); // kind ("read" or "write"), version, start, end

fn violations(history: &[Op]) -> Vec<u32> {
    // your code here
    vec![]
}
//== solution
type Op = (&'static str, u32, u32, u32); // kind ("read" or "write"), version, start, end

fn violations(history: &[Op]) -> Vec<u32> {
    let mut bad = vec![];
    for &(kind, version, start, end) in history {
        if kind != "read" {
            continue;
        }
        let too_old = history.iter().any(|&(_, v, _, e)| e < start && v > version);
        let from_future = history.iter().any(|&(k, v, s, _)| k == "write" && v == version && s > end);
        if too_old || from_future {
            bad.push(start);
        }
    }
    bad.sort();
    bad
}
//== tests
violations(&[("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 5, 8)])
violations(&[("write", 1, 0, 6), ("read", 1, 2, 4), ("read", 0, 3, 8)])
violations(&[("write", 1, 0, 2), ("read", 0, 3, 4), ("write", 2, 5, 9), ("read", 1, 6, 7)])
violations(&[("read", 1, 0, 1), ("write", 1, 2, 3)])
violations(&[("write", 1, 0, 2), ("write", 2, 3, 9), ("read", 2, 4, 5), ("read", 1, 6, 7), ("read", 1, 8, 10)])
