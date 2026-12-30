// 7.5 Several regions and disaster recovery
// Program "spare" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 spare.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How full may each region be, so that the others can carry its customers when it is gone?
fn main() {
    let total = 900.0; // requests per second of the whole shop, in hundreds

    println!("regions   load each   room each needs   bought in all   idle on a normal day");
    for n in [2.0, 3.0, 4.0, 6.0] {
        let normal = total / n;
        let needed = total / (n - 1.0); // one region is gone, the rest shares everything
        let bought = needed * n;
        let idle = 100.0 * (1.0 - total / bought);
        println!("{n:4}      {normal:7.0}      {needed:9.0}       {bought:9.0}          {idle:7.0}%");
    }
}
