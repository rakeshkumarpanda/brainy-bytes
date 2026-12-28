// 7.6 Containers and Kubernetes from zero
// Program "hpa" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 hpa.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The rule of the Horizontal Pod Autoscaler, minute by minute. Each pod uses 1 percent of its request for each request per second.
const TARGET: f64 = 60.0; // percent of the requested processor time
const LOWEST: u32 = 2;
const HIGHEST: u32 = 20;

fn main() {
    let mut pods = 3;
    let traffic = [150, 180, 190, 420, 900, 900, 400, 120]; // requests per second in each minute

    for (minute, rps) in traffic.into_iter().enumerate() {
        let used = f64::from(rps) / f64::from(pods); // average percent for each pod
        let ratio = used / TARGET;
        let want = if (ratio - 1.0).abs() <= 0.1 { pods } else { (f64::from(pods) * ratio).ceil() as u32 };
        let want = want.clamp(LOWEST, HIGHEST);
        println!("minute {minute}: {rps:4} per second, {pods:2} pods at {used:4.0}%, ratio {ratio:4.2}, next: {want:2} pods");
        pods = want;
    }
}
