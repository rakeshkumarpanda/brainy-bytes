// 8.5 Design nearby search and ride hailing
// Program "geohash" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 geohash.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// From two numbers to one short word: the geohash of a place, and the edge where the trick fails.
const LETTERS: &[u8; 32] = b"0123456789bcdefghjkmnpqrstuvwxyz"; // 32 letters, so each one stands for 5 bits

fn geohash(lat: f64, lon: f64, length: usize) -> String {
    let bits = length * 5 / 2; // half of the bits for each direction
    let size = f64::from(1u32 << bits); // so many columns and rows
    let x = ((lon + 180.0) / 360.0 * size) as u32; // which column of the world, counted from the west
    let y = ((lat + 90.0) / 180.0 * size) as u32; // which row, counted from the south
    let (columns, rows) = (format!("{x:0bits$b}"), format!("{y:0bits$b}"));
    let mixed: Vec<char> = columns.chars().zip(rows.chars()).flat_map(|(a, b)| [a, b]).collect();
    let number = |five: &[char]| five.iter().fold(0, |n, &bit| n * 2 + usize::from(bit == '1'));
    mixed.chunks(5).map(|five| char::from(LETTERS[number(five)])).collect()
}

fn main() {
    let places = [
        ("cafe", 12.9712, 77.6050),
        ("bank, 60 m away", 12.9716, 77.6054),
        ("park, 3 km away", 12.9760, 77.5790),
        ("Mysuru, 130 km away", 12.2958, 76.6394),
    ];
    for (name, lat, lon) in places {
        println!("{name:22} {}", geohash(lat, lon, 6));
    }

    println!("two doors of one shop {} {}", geohash(12.9712, 77.60741, 6), geohash(12.9712, 77.60743, 6));
}
