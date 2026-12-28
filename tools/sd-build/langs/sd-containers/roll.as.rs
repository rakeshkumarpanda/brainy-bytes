//== starter
fn next_step(wanted: i32, surge: i32, missing: i32, old: i32, new_ready: i32, new_starting: i32) -> (i32, i32) {
    // your code here
    (0, 0)
}
//== solution
fn next_step(wanted: i32, surge: i32, missing: i32, old: i32, new_ready: i32, new_starting: i32) -> (i32, i32) {
    let stop = (old + new_ready - (wanted - missing)).clamp(0, old);
    let left = old - stop;
    let fresh = new_ready + new_starting;
    let start = (wanted - fresh).min(wanted + surge - left - fresh).max(0);
    (stop, start)
}
//== tests
next_step(4, 1, 0, 4, 0, 0)
next_step(4, 1, 0, 4, 0, 1)
next_step(4, 1, 0, 4, 1, 0)
next_step(4, 0, 1, 4, 0, 0)
next_step(4, 1, 0, 1, 4, 0)
