//== starter
fn percentile(values: &[u32], p: usize) -> u32 {
    // your code here. values.to_vec() makes a copy that you can sort
    0
}
//== solution
fn percentile(values: &[u32], p: usize) -> u32 {
    let mut ordered = values.to_vec();
    ordered.sort();
    let rank = (p * ordered.len()).div_ceil(100).max(1);
    ordered[rank - 1]
}
//== tests
percentile(&[12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50)
percentile(&[12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95)
percentile(&[5, 1, 3], 99)
percentile(&[7, 9], 0)
