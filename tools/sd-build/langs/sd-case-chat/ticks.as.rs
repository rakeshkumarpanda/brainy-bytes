//== starter
type Mark = (u32, u32); // delivered and read

fn ticks(n: u32, marks: &[Mark]) -> &'static str {
    // your code here
    ""
}

fn merge(old: Mark, new: Mark) -> Mark {
    // your code here
    old
}
//== solution
type Mark = (u32, u32); // delivered and read

fn ticks(n: u32, marks: &[Mark]) -> &'static str {
    if marks.iter().all(|&(_, read)| read >= n) {
        "read"
    } else if marks.iter().all(|&(delivered, _)| delivered >= n) {
        "delivered"
    } else {
        "sent"
    }
}

fn merge(old: Mark, new: Mark) -> Mark {
    (old.0.max(new.0), old.1.max(new.1))
}
//== tests
ticks(5, &[(7, 6), (5, 5)])
ticks(5, &[(7, 6), (5, 4)])
ticks(5, &[(7, 6), (4, 4)])
merge((5, 3), (4, 4))
merge(merge((0, 0), (9, 9)), (2, 1))
