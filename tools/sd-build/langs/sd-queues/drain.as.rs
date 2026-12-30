//== starter
fn drain(arrivals: &[u32], capacity: u32) -> (u32, u32) {
    // your code here
    (0, 0)
}
//== solution
fn drain(arrivals: &[u32], capacity: u32) -> (u32, u32) {
    let (mut waiting, mut largest, mut minutes) = (0_u32, 0, 0);
    for new in arrivals {
        waiting = (waiting + new).saturating_sub(capacity); // stops at zero
        largest = largest.max(waiting);
        if waiting > 0 {
            minutes += 1;
        }
    }
    (largest, minutes)
}
//== tests
drain(&[40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40], 100)
drain(&[10, 10], 10)
drain(&[5, 5, 5], 4)
drain(&[], 5)
drain(&[2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1], 4)
