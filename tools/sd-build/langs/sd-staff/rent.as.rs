//== starter
fn wins(build: f64, care: f64, fee: f64, growth: f64, months: i32) -> i32 {
    // your code here
    -1
}
//== solution
fn wins(build: f64, care: f64, fee: f64, growth: f64, months: i32) -> i32 {
    let (mut built, mut rented) = (build, 0.0);
    for month in 1..=months {
        built += care;
        rented += fee * (1.0 + growth / 100.0).powi((month - 1) / 12);
        if built < rented {
            return month;
        }
    }
    0
}
//== tests
wins(120000.0, 2000.0, 7000.0, 0.0, 60)
wins(162000.0, 4500.0, 4000.0, 50.0, 60)
wins(162000.0, 4500.0, 4000.0, 0.0, 60)
wins(1000.0, 0.0, 2000.0, 10.0, 12)
