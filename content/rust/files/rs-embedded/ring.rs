// 5.3 no_std and embedded Rust
// Example "ring" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

// Only core features: a fixed size buffer, no heap. This compiles in a no_std program too.
struct Ring<const N: usize> {
    data: [u16; N],
    next: usize,
    filled: usize,
}

impl<const N: usize> Ring<N> {
    const fn new() -> Self {
        Ring { data: [0; N], next: 0, filled: 0 }
    }
    fn push(&mut self, v: u16) {
        self.data[self.next] = v;
        self.next = (self.next + 1) % N;          // wrap around, oldest value is replaced
        if self.filled < N {
            self.filled += 1;
        }
    }
    fn average(&self) -> Option<u16> {
        if self.filled == 0 {
            return None;
        }
        let sum: u32 = self.data[..self.filled].iter().map(|&v| v as u32).sum();
        Some((sum / self.filled as u32) as u16)
    }
}

fn main() {
    let mut temps: Ring<4> = Ring::new();
    for reading in [210, 214, 230, 226, 240, 238] {   // tenths of a degree from a sensor
        temps.push(reading);
        println!("read {reading}, average of the last {} = {:?}", temps.filled, temps.average());
    }
    println!("memory used by the buffer: {} bytes", core::mem::size_of::<Ring<4>>());
}
