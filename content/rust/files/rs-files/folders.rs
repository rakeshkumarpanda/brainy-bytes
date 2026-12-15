// 4.7 Files, folders and processes
// Example "folders" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fs;
use std::io;
use std::path::Path;

// Walk a folder tree and add up file sizes, like `du`
fn total_size(dir: &Path) -> io::Result<u64> {
    let mut sum = 0;
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let meta = entry.metadata()?;
        sum += if meta.is_dir() { total_size(&entry.path())? } else { meta.len() };
    }
    Ok(sum)
}

// Save safely: write a temporary file, then rename it over the old one
fn save_atomic(path: &Path, data: &str) -> io::Result<()> {
    let tmp = path.with_extension("tmp");
    fs::write(&tmp, data)?;
    fs::rename(&tmp, path)                        // a rename is all or nothing on the same disk
}

fn main() -> io::Result<()> {
    fs::create_dir_all("shop/bills/2026")?;
    fs::write("shop/readme.txt", "Sharma Sweets")?;
    fs::write("shop/bills/2026/jan.txt", "ladoo 4\nsamosa 2\n")?;
    fs::write("shop/bills/2026/feb.txt", "jalebi 10\n")?;

    let mut names: Vec<String> = fs::read_dir("shop/bills/2026")?
        .map(|e| e.map(|e| e.file_name().to_string_lossy().into_owned()))
        .collect::<io::Result<_>>()?;
    names.sort();                                 // read_dir gives no fixed order
    println!("bills: {names:?}");
    println!("total size: {} bytes", total_size(Path::new("shop"))?);

    save_atomic(Path::new("shop/readme.txt"), "Sharma Sweets, Pune")?;
    println!("readme: {}", fs::read_to_string("shop/readme.txt")?);
    println!("tmp left behind: {}", Path::new("shop/readme.tmp").exists());

    fs::copy("shop/bills/2026/jan.txt", "shop/jan-copy.txt")?;
    fs::remove_dir_all("shop/bills")?;
    println!("bills folder gone: {}", !Path::new("shop/bills").exists());
    Ok(())
}
