// 1.3 Latency numbers, percentiles and estimation
// Program "one_machine" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Compile it with rustc --edition 2024 one_machine.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// How many small operations per second can one machine do? Two standard tools, one Postgres and one Redis.
// Everything runs on this one computer: the tools and the servers share its processor cores.
use std::process::Command;
use std::{env, error::Error, thread};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

fn out(command: &str) -> Result<String> {
    let mut words = command.split(' ');
    let answer = Command::new(words.next().unwrap_or_default()).args(words).output()?;
    if !answer.status.success() {
        return Err(format!("this command failed: {command}").into());
    }
    Ok(String::from_utf8(answer.stdout)?)
}

/// Finds the number after "name = " in the report of pgbench.
fn find(text: &str, name: &str) -> Result<f64> {
    let (_, rest) = text.split_once(&format!("{name} = ")).ok_or("the report has another form")?;
    Ok(rest.split_whitespace().next().unwrap_or_default().parse()?)
}

/// Rounds to hundreds, because the last digits are noise, and writes 10000 as 10,000.
fn nice(n: f64) -> String {
    let whole = (n / 100.0).round() as u64 * 100;
    format!("{},{:03}", whole / 1000, whole % 1000)
}

fn main() -> Result<()> {
    let pgbench = env::var("PGBENCH").unwrap_or("/usr/lib/postgresql/16/bin/pgbench".into());
    let redis_url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let redis_port = redis_url.trim_end_matches("/0").rsplit(':').next().unwrap_or("6379");

    println!("processor cores on this machine: {}", thread::available_parallelism()?);
    out(&format!("{pgbench} -i -q -s 10"))?;
    for clients in [1, 8, 32] {
        let text = out(&format!("{pgbench} -S -M prepared -c {clients} -j 2 -T 5"))?;
        let (rate, wait) = (find(&text, "tps")?, find(&text, "latency average")?);
        println!("Postgres, {clients:2} clients {:>9} indexed reads a second, {wait:.2} ms each", nice(rate));
    }
    for clients in [1, 50] {
        let text = out(&format!("redis-benchmark -p {redis_port} -t get -n 200000 -c {clients} --csv"))?;
        let last = text.lines().last().unwrap_or_default();
        let rate = last.split(',').nth(1).unwrap_or_default().trim_matches('"').parse()?;
        println!("Redis,    {clients:2} clients {:>9} reads a second", nice(rate));
    }
    Ok(())
}
