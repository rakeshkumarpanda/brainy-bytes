//== starter
fn shrink(numbers: &[i32], fails: impl Fn(&[i32]) -> bool) -> Vec<i32> {
    // to_vec() makes a list of your own, and remove(i) takes a number out of it.
    numbers.to_vec()
}
//== solution
fn shrink(numbers: &[i32], fails: impl Fn(&[i32]) -> bool) -> Vec<i32> {
    let mut now = numbers.to_vec();
    let mut i = 0;
    while i < now.len() {
        let mut shorter = now.clone();
        shorter.remove(i);
        if fails(&shorter) {
            now = shorter;
        } else {
            i += 1;
        }
    }
    now
}
//== tests
shrink(&[17, 4, 23, 9, 4, 12], |l| (1..l.len()).any(|i| l[i..].contains(&l[i - 1])))
shrink(&[1, 30, 2, 40], |l| l.iter().any(|x| *x > 20))
shrink(&[5, 6], |l| l.iter().sum::<i32>() == 11)
shrink(&[1, 2, 3], |_| true)
