// 2.2 Generics: code for many types
// Example "constgen" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug)]
struct Grid<const W: usize, const H: usize> {
    cells: [[u8; W]; H],
}

impl<const W: usize, const H: usize> Grid<W, H> {
    fn new() -> Self {
        Grid { cells: [[0; W]; H] }
    }
    fn area(&self) -> usize {
        W * H
    }
}

fn sum<const N: usize>(nums: [i32; N]) -> i32 {
    nums.iter().sum()
}

fn main() {
    let small: Grid<3, 2> = Grid::new();
    let big = Grid::<8, 8>::new();
    println!("{small:?} has {} cells", small.area());
    println!("a chess board has {} cells, {} bytes", big.area(), std::mem::size_of::<Grid<8, 8>>());
    println!("{} {}", sum([1, 2, 3]), sum([10; 5]));
}
