//== starter
fn first_bad(n: u32, is_bad: impl Fn(u32) -> bool) -> (u32, u32) {
    // your code here
    (0, 0)
}
//== solution
fn first_bad(n: u32, is_bad: impl Fn(u32) -> bool) -> (u32, u32) {
    let (mut low, mut high, mut calls) = (1, n + 1, 0);
    while low < high {
        let middle = (low + high) / 2;
        calls += 1;
        if is_bad(middle) {
            high = middle;
        } else {
            low = middle + 1;
        }
    }
    (if low <= n { low } else { 0 }, calls)
}
//== tests
first_bad(8, |v| v >= 6)
first_bad(1000, |v| v >= 731)
first_bad(8, |_| false)
first_bad(8, |_| true)
first_bad(1, |_| true)
