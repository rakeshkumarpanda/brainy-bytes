// 4.7 Files, folders and processes
// Example "readwrite" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fs::{self, File, OpenOptions};
use std::io::{self, BufRead, BufReader, BufWriter, Write};

fn main() -> io::Result<()> {
    // Write a whole file in one call, then read it back
    fs::write("sales.csv", "city,amount\nPune,250\nDelhi,120\n")?;
    let text = fs::read_to_string("sales.csv")?;
    print!("{text}");

    // Append without wiping what is there
    let mut f = OpenOptions::new().append(true).open("sales.csv")?;
    writeln!(f, "Chennai,90")?;

    // Many small writes: BufWriter collects them and writes in big pieces
    let mut w = BufWriter::new(File::create("big.csv")?);
    for i in 0..1000 {
        writeln!(w, "row{i},{}", i % 7)?;
    }
    w.flush()?;                                   // push the last bytes out, and see any error

    // Read line by line without loading the file into memory
    let reader = BufReader::new(File::open("sales.csv")?);
    let mut total = 0;
    for line in reader.lines().skip(1) {
        let line = line?;
        let amount: u32 = line.split(',').nth(1).unwrap().parse().unwrap();
        total += amount;
    }
    println!("total of sales.csv: {total}");
    println!("big.csv: {} bytes, {} lines", fs::metadata("big.csv")?.len(), fs::read_to_string("big.csv")?.lines().count());
    println!("exists: {} {}", fs::exists("big.csv")?, fs::exists("missing.csv")?);
    Ok(())
}
