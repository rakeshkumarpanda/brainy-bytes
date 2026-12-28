//== starter
fn cells(x: i32, y: i32, r: i32, size: i32) -> Vec<(i32, i32)> {
    // your code here
    vec![(x / size, y / size)]
}
//== solution
fn cells(x: i32, y: i32, r: i32, size: i32) -> Vec<(i32, i32)> {
    let touched = |middle: i32| (middle - r).max(0) / size..=(middle + r) / size;
    touched(x).flat_map(|i| touched(y).map(move |j| (i, j))).collect()
}
//== tests
cells(49, 45, 15, 25)
cells(12, 12, 5, 25)
cells(49, 45, 25, 10).len()
cells(2, 2, 5, 25)
