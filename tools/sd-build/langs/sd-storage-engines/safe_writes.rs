//@note A File of Rust has no buffer of its own, so every write goes to the operating system. The method sync_all is the fsync of Rust.
//@varies The times depend on the disk and on the language, so they differ from run to run. The order and the large gaps stay the same.
// What does a safe write cost? 200 small records: one fsync for each of them, then one fsync for groups of 20.
use std::path::Path;
use std::time::Instant;
use std::{env, fs, io, io::Write, process};

/// Returns the time for each record in microseconds. A group of None means: never wait for the disk.
fn write_log(path: &Path, records: usize, group: Option<usize>) -> io::Result<f64> {
    let record = format!("{:100}", "transaction 4711 committed");
    let mut file = fs::File::create(path)?;
    let start = Instant::now();
    for i in 1..=records {
        //@ Rust does not hold anything back here, each write goes to the operating system.
        file.write_all(record.as_bytes())?; // the operating system has it, the disk perhaps not
        if group.is_some_and(|size| i % size == 0) {
            //@ Wait until the disk says that it has the data.
            file.sync_all()?;
        }
    }
    Ok(start.elapsed().as_secs_f64() * 1e6 / records as f64)
}

fn main() -> io::Result<()> {
    let folder = env::temp_dir().join(format!("safe-{}", process::id()));
    fs::create_dir_all(&folder)?;
    let path = folder.join("log");
    write_log(&path, 50, Some(1))?; // warm up
    println!("one fsync for each record:   {:8.1} microseconds for each record", write_log(&path, 200, Some(1))?);
    //@ One wait for twenty records.
    println!("one fsync for 20 records:    {:8.1} microseconds for each record", write_log(&path, 200, Some(20))?);
    println!("no fsync, not safe:          {:8.1} microseconds for each record", write_log(&path, 200, None)?);
    fs::remove_dir_all(folder)
}
