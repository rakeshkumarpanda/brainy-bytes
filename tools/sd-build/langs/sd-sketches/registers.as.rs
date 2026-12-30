//== starter
fn add(regs: &[i32], bits: &str, b: usize) -> Vec<i32> {
    // your code here
    regs.to_vec()
}

fn merge(x: &[i32], y: &[i32]) -> Vec<i32> {
    // your code here
    x.to_vec()
}

fn estimate(regs: &[i32], alpha: f64) -> f64 {
    // your code here
    0.0
}
//== solution
fn add(regs: &[i32], bits: &str, b: usize) -> Vec<i32> {
    let (first, rest) = bits.split_at(b);
    let i = usize::from_str_radix(first, 2).expect("only the letters 0 and 1");
    let rank = rest.find('1').unwrap_or(rest.len()) as i32 + 1;
    let mut out = regs.to_vec();
    out[i] = out[i].max(rank);
    out
}

fn merge(x: &[i32], y: &[i32]) -> Vec<i32> {
    x.iter().zip(y).map(|(a, b)| *a.max(b)).collect()
}

fn estimate(regs: &[i32], alpha: f64) -> f64 {
    let m = regs.len() as f64;
    let empty = regs.iter().filter(|r| **r == 0).count() as f64;
    let mut e = alpha * m * m / regs.iter().map(|r| 2f64.powi(-r)).sum::<f64>();
    if e <= 2.5 * m && empty > 0.0 {
        e = m * (m / empty).ln();
    }
    (e * 10.0).round() / 10.0
}
//== tests
add(&[0, 0, 0, 0], "10001", 2)
add(&[0, 0, 5, 0], "10001", 2)
add(&[0, 0], "0000", 1)
merge(&[1, 4, 0], &[2, 3, 0])
estimate(&[1, 0, 0, 2], 0.7)
estimate(&[3, 2, 4, 2], 0.5)
estimate(&[4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673)
