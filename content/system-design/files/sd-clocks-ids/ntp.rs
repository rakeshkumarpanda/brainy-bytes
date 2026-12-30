// 4.2 Time, order and unique ids
// Program "ntp" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 ntp.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How a computer asks for the time. The server is right, our clock is 300 ms behind.
const OUR_ERROR: i32 = -300;

/// All in ms. Returns the four readings, and the journey and the correction that the computer calculates from them.
fn ask(there: i32, inside: i32, back: i32) -> ([i32; 4], i32, f64) {
    let true_time = 10_000; // the true time when we ask
    let t1 = true_time + OUR_ERROR; // our clock, when the question leaves
    let t2 = true_time + there; // clock of the server, when it arrives
    let t3 = t2 + inside; // clock of the server, when the answer leaves
    let t4 = t3 + back + OUR_ERROR; // our clock, when the answer arrives
    let travel = (t4 - t1) - (t3 - t2);
    let offset = f64::from((t2 - t1) + (t3 - t4)) / 2.0;
    ([t1, t2, t3, t4], travel, offset)
}

fn main() {
    println!("  there  back      t1     t2     t3     t4   travel   correction   still wrong by");
    for (there, back) in [(20, 20), (100, 100), (20, 100), (10, 210)] {
        let ([t1, t2, t3, t4], travel, offset) = ask(there, 5, back);
        println!("{there:7}{back:6}{t1:8}{t2:7}{t3:7}{t4:7}{travel:9}{offset:13.0}{:17.0} ms", 300.0 - offset);
    }

    println!();
    for ppm in [20.0, 50.0, 200.0] {
        let (day, half) = (ppm * 86400.0 / 1000.0, ppm * 30.0 / 1000.0);
        println!("a clock that is {ppm:3} millionths too fast gains {day:7.1} ms a day, {half:4.1} ms in 30 seconds");
    }
}
