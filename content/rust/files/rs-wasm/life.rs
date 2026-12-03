// 4.5 WebAssembly: Rust in the browser
// Example "life" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

// The heart of the Rust and WebAssembly book's Game of Life, run natively here.
// In the browser the same struct sits in WebAssembly memory and JavaScript only draws it.
#[derive(Clone, PartialEq)]
struct Universe {
    w: usize,
    h: usize,
    cells: Vec<bool>,
}

impl Universe {
    fn live_neighbours(&self, r: usize, c: usize) -> u8 {
        let mut n = 0;
        for dr in [self.h - 1, 0, 1] {
            for dc in [self.w - 1, 0, 1] {
                if dr == 0 && dc == 0 { continue }
                let (rr, cc) = ((r + dr) % self.h, (c + dc) % self.w);   // the edges wrap around
                n += self.cells[rr * self.w + cc] as u8;
            }
        }
        n
    }

    fn tick(&mut self) {
        let mut next = self.cells.clone();
        for r in 0..self.h {
            for c in 0..self.w {
                let alive = self.cells[r * self.w + c];
                next[r * self.w + c] = matches!((alive, self.live_neighbours(r, c)), (true, 2) | (true, 3) | (false, 3));
            }
        }
        self.cells = next;
    }

    fn draw(&self) -> String {
        self.cells.chunks(self.w).map(|row| row.iter().map(|&a| if a { '#' } else { '.' }).collect::<String>()).collect::<Vec<_>>().join("\n")
    }
}

fn main() {
    let mut u = Universe { w: 6, h: 6, cells: vec![false; 36] };
    for (r, c) in [(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)] {   // a glider
        u.cells[r * 6 + c] = true;
    }
    for step in 0..3 {
        println!("generation {step}\n{}\n", u.draw());
        u.tick();
    }
}
