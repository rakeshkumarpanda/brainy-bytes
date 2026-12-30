// 3.3 Logs, LSM trees and B-trees
// Program "safe_writes" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 safe_writes.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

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
        file.write_all(record.as_bytes())?; // the operating system has it, the disk perhaps not
        if group.is_some_and(|size| i % size == 0) {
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
    println!("one fsync for 20 records:    {:8.1} microseconds for each record", write_log(&path, 200, Some(20))?);
    println!("no fsync, not safe:          {:8.1} microseconds for each record", write_log(&path, 200, None)?);
    fs::remove_dir_all(folder)
}
