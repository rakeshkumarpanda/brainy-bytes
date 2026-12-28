//== starter
fn player(line: &[f64], sizes: &[f64]) -> (Vec<f64>, f64) {
    // your code here
    (vec![], 0.0)
}
//== solution
fn player(line: &[f64], sizes: &[f64]) -> (Vec<f64>, f64) {
    let smallest = sizes.iter().copied().fold(f64::INFINITY, f64::min);
    let mut chosen = Vec::new();
    let (mut still, mut buffer) = (0.0_f64, 0.0_f64);
    for (n, speed) in line.iter().enumerate() {
        let fits = sizes.iter().copied().filter(|s| n > 0 && *s <= 0.8 * line[n - 1]);
        let size = fits.fold(smallest, f64::max);
        chosen.push(size);
        if n > 0 {
            let load = 4.0 * size / speed;
            still += (load - buffer).max(0.0);
            buffer = (buffer - load).max(0.0);
        }
        buffer += 4.0;
    }
    (chosen, (still * 10.0).round() / 10.0)
}
//== tests
player(&[7.0, 7.0, 1.0], &[1.0, 2.5, 5.0])
player(&[5.0, 5.0, 2.0, 1.0], &[1.0, 2.5, 5.0])
player(&[1.0, 1.0, 1.0], &[2.0, 4.0])
