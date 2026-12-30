//@note The method to_le_bytes turns a number into its bytes, with the lowest byte first, as struct.pack does in Python. The compression comes from the crate flate2 and the random numbers from the crate rand.
//@varies The random numbers of Rust are others than those of Python, and flate2 has its own version of zlib, so the sizes after the compression differ a little. The order of the columns is the same.
// 200,000 orders in two files: row after row, and column after column. One report needs only two of the columns.
use flate2::{Compression, write::ZlibEncoder};
use rand::{RngExt, SeedableRng, rngs::StdRng};
use std::io::{self, Write};
use std::{env, fs, process};

const N: usize = 200_000;
const NAMES: [&str; 5] = ["number", "day", "country", "amount", "comment"];

/// India has 60 percent of the orders, Germany 15 and so on.
fn random_country(random: &mut StdRng) -> &'static [u8] {
    match random.random_range(0..100) {
        0..60 => b"IN",
        60..75 => b"DE",
        75..90 => b"US",
        90..97 => b"BR",
        _ => b"JP",
    }
}

/// The size after the compression in percent.
fn compressed(raw: &[u8]) -> io::Result<f64> {
    let mut zlib = ZlibEncoder::new(vec![], Compression::default());
    zlib.write_all(raw)?;
    Ok(100.0 * zlib.finish()?.len() as f64 / raw.len() as f64)
}

/// The number that begins at this place.
fn int_at(data: &[u8], at: usize) -> i64 {
    i64::from(i32::from_le_bytes([data[at], data[at + 1], data[at + 2], data[at + 3]]))
}

/// Writes 10000 as 10,000.
fn thousands(n: usize) -> String {
    if n < 1000 {
        return n.to_string();
    }
    format!("{},{:03}", thousands(n / 1000), n % 1000)
}

fn main() -> io::Result<()> {
    let mut random = StdRng::seed_from_u64(7);
    let mut rows: Vec<u8> = vec![];
    let mut columns: [Vec<u8>; 5] = Default::default();
    for i in 0..N {
        let number = (1_000_000 + i as i64).to_le_bytes(); // order number, 8 bytes
        let day = (20_000 + i as i32 / 2_000).to_le_bytes(); // day, 4 bytes, the orders arrive in order of time
        let country = random_country(&mut random); // 2 bytes
        let amount = random.random_range(100..=5_000_i32).to_le_bytes(); // amount, 4 bytes
        //@ A comment of noise. It stands for text that cannot be compressed.
        let comment: [u8; 32] = random.random();
        let order: [&[u8]; 5] = [&number, &day, country, &amount, &comment];
        //@ One order as 50 bytes, all five values side by side.
        rows.extend(order.concat());
        for (column, value) in columns.iter_mut().zip(order) {
            column.extend(value);
        }
    }

    let folder = env::temp_dir().join(format!("orders-{}", process::id()));
    fs::create_dir_all(&folder)?;
    fs::write(folder.join("rows"), &rows)?;
    for (name, column) in NAMES.iter().zip(&columns) {
        //@ One file for each column.
        fs::write(folder.join(name), column)?;
    }
    let total = columns.iter().map(Vec::len).sum();
    println!("row file {} bytes, column files {} bytes", thousands(rows.len()), thousands(total));

    //@ The whole file must be read to get two of the five values.
    let data = fs::read(folder.join("rows"))?; // question: total amount for India
    let from_rows: i64 = data.chunks(50).filter(|order| &order[12..14] == b"IN").map(|order| int_at(order, 14)).sum();
    //@ Two small files are enough. The position in the file connects them: entry 17 of both belongs to order 17.
    let (country, amount) = (fs::read(folder.join("country"))?, fs::read(folder.join("amount"))?);
    let from_columns: i64 = (0..N).filter(|i| &country[2 * i..2 * i + 2] == b"IN").map(|i| int_at(&amount, 4 * i)).sum();
    println!("same answer: {}", from_rows == from_columns);
    println!("bytes read: rows {}, columns {}", thousands(data.len()), thousands(country.len() + amount.len()));

    println!("compressed with zlib");
    //@ The same general compression for both, to be fair.
    println!("  row file   {:5.1}% of its size", compressed(&data)?);
    for name in NAMES {
        println!("  {name:9}  {:5.1}% of its size", compressed(&fs::read(folder.join(name))?)?);
    }
    fs::remove_dir_all(folder)
}
