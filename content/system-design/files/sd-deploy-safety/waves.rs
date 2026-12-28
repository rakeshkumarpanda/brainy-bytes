// 7.3 Changing code and settings safely
// Program "waves" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 waves.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A release walks through 24 cells. How many people meet a fault that shows itself only after some hours?
const CELLS: u32 = 24;

struct Plan {
    name: &'static str,
    waves: &'static [u32],
    first_bake: u32,
    bake: u32,
}

impl Plan {
    /// Returns the cells reached and the hours until we stop, or the full journey if nothing is found in time.
    fn walk(&self, shows_after: u32) -> (u32, u32) {
        let (mut clock, mut reached) = (0, 0);
        for (i, size) in self.waves.iter().enumerate() {
            reached += size;
            let wait = if i == 0 { self.first_bake } else { self.bake };
            if clock + wait >= shows_after {
                return (reached, shows_after); // the first cell has been running since hour 0
            }
            clock += wait;
        }
        (reached, clock)
    }
}

fn main() {
    let plans = [
        Plan { name: "all cells at once     ", waves: &[24], first_bake: 0, bake: 0 },
        Plan { name: "waves, 1 h between    ", waves: &[1, 1, 2, 4, 8, 8], first_bake: 1, bake: 1 },
        Plan { name: "waves, 12 h then 4 h  ", waves: &[1, 1, 2, 4, 8, 8], first_bake: 12, bake: 4 },
    ];
    println!("plan                    journey   fault shows after:  1 h      6 h      20 h");
    for plan in &plans {
        let (_, journey) = plan.walk(u32::MAX);
        let cells_hit = [1, 6, 20].map(|hours| format!("{:3}/{CELLS}", plan.walk(hours).0));
        println!("{}  {journey:4} h                      {}", plan.name, cells_hit.join("   "));
    }
}
