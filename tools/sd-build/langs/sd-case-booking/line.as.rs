//== starter
fn line(tickets: f64, basket: f64, share: f64, number: u32, per_minute: u32) -> (bool, u32) {
    // your code here
    (true, 0)
}
//== solution
fn line(tickets: f64, basket: f64, share: f64, number: u32, per_minute: u32) -> (bool, u32) {
    let last = tickets / basket / share;
    if f64::from(number) > last {
        return (false, 0);
    }
    (true, number.div_ceil(per_minute))
}
//== tests
line(60000.0, 2.5, 0.6, 5120, 3000)
line(60000.0, 2.5, 0.6, 40001, 3000)
line(100.0, 1.0, 0.5, 200, 50)
line(100.0, 1.0, 0.5, 201, 50)
