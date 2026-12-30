//== starter
fn peak_qps(dau: u64, actions_each: u64, peak_factor: f64) -> u64 {
    // your code here. The actions of a day do not fit into a u32, so the types are u64
    0
}
//== solution
fn peak_qps(dau: u64, actions_each: u64, peak_factor: f64) -> u64 {
    let per_day = dau * actions_each;
    (per_day as f64 / 86_400.0 * peak_factor).round() as u64
}
//== tests
peak_qps(50_000_000, 2, 3.0)
peak_qps(86_400, 1, 1.0)
peak_qps(1_000_000, 10, 2.0)
peak_qps(200_000_000, 40, 3.0)
