// 7.6 Containers and Kubernetes from zero
// Program "limits" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 limits.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Two promises that the Linux kernel keeps for every container: how much memory, and how much processor time.
use std::error::Error;
use std::io::{self, Write};
use std::os::unix::process::ExitStatusExt;
use std::path::{Path, PathBuf};
use std::process::{Command, ExitStatus, Stdio};
use std::time::{Duration, Instant};
use std::{env, fs, hint};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

const ROOT: &str = "/sys/fs/cgroup";

/// Newer systems have version 2, older ones version 1.
fn v2() -> bool {
    Path::new(ROOT).join("cgroup.controllers").exists()
}

fn group(kind: &str, name: &str) -> io::Result<PathBuf> {
    let mut path = PathBuf::from(ROOT);
    if v2() {
        fs::write(path.join("cgroup.subtree_control"), format!("+{kind}"))?;
    } else {
        path.push(kind);
    }
    path.push(name);
    fs::create_dir_all(&path)?;
    Ok(path)
}

fn run_in(path: &Path, program: &str) -> io::Result<(ExitStatus, String)> {
    let mut child =
        Command::new(env::current_exe()?).arg(program).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn()?;
    fs::write(path.join("cgroup.procs"), child.id().to_string())?;
    if let Some(mut input) = child.stdin.take() {
        writeln!(input, "go")?;
    }
    let done = child.wait_with_output()?;
    let text = String::from_utf8_lossy(&done.stdout);
    Ok((done.status, text.lines().last().unwrap_or_default().to_string())) // only the last line is needed
}

fn hungry() {
    let mut held = Vec::new();
    for _ in 0..20 {
        held.push(vec![b'x'; 10_000_000]); // ten million bytes, really written
        println!("{}", held.len() * 10);
    }
}

fn busy() -> Result<()> {
    let start = Instant::now();
    while start.elapsed() < Duration::from_secs(3) {
        hint::spin_loop();
    }
    let nanoseconds: f64 = fs::read_to_string("/proc/self/schedstat")?.split(' ').next().unwrap_or_default().parse()?;
    println!("{:.1}", nanoseconds / 1e9);
    Ok(())
}

fn pauses(cpu: &Path) -> Result<u64> {
    let text = fs::read_to_string(cpu.join("cpu.stat"))?;
    let number = text.lines().find_map(|line| line.strip_prefix("nr_throttled ")).ok_or("no nr_throttled")?;
    Ok(number.parse()?)
}

fn main() -> Result<()> {
    if let Some(program) = env::args().nth(1) {
        io::stdin().read_line(&mut String::new())?; // wait for the start signal
        if program == "busy" {
            return busy();
        }
        hungry();
        return Ok(());
    }
    let mem = group("memory", "sd-memory")?;
    fs::write(mem.join(if v2() { "memory.max" } else { "memory.limit_in_bytes" }), "100000000")?;
    let (status, size) = run_in(&mem, "hungry")?;
    println!("memory limit 100 MB, the program wants 200 MB");
    println!("   last size it reported: {size} MB");
    match status.signal() {
        Some(number) => println!("   it ended with signal: {number}"),
        None => println!("   it ended with: {status}"),
    }

    let cpu = group("cpu", "sd-cpu")?;
    for share in [100, 50, 20] {
        if v2() {
            fs::write(cpu.join("cpu.max"), format!("{} 100000", share * 1000))?;
        } else {
            fs::write(cpu.join("cpu.cfs_quota_us"), (share * 1000).to_string())?;
        }
        let before = pauses(&cpu)?;
        let (_, work) = run_in(&cpu, "busy")?;
        let stopped = if pauses(&cpu)? - before > 5 { "often" } else { "hardly ever" };
        println!("limit {share:3} ms of every 100 ms: 3 seconds on the clock, about {work} s of work, stopped {stopped}");
    }
    fs::remove_dir(&mem)?;
    fs::remove_dir(&cpu)?;
    Ok(())
}
