//@note The work is done by two tools, pgbench and redis-benchmark. The program only starts them with std::process::Command and reads their text, so the language makes no difference to the numbers.
//@varies The numbers depend on the processor and on what else runs on it.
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
    //@ pgbench comes with Postgres. Set PGBENCH if it lives in another place on your computer.
    let pgbench = env::var("PGBENCH").unwrap_or("/usr/lib/postgresql/16/bin/pgbench".into());
    let redis_url = env::var("SD_REDIS_URL").unwrap_or("redis://127.0.0.1:6379/0".into());
    let redis_port = redis_url.trim_end_matches("/0").rsplit(':').next().unwrap_or("6379");

    println!("processor cores on this machine: {}", thread::available_parallelism()?);
    //@ Fill a table with 1,000,000 rows. All of it fits in memory.
    out(&format!("{pgbench} -i -q -s 10"))?;
    for clients in [1, 8, 32] {
        //@ -S means only reads, one row by its key. -c is how many clients ask at the same time, -T is the length in seconds.
        let text = out(&format!("{pgbench} -S -M prepared -c {clients} -j 2 -T 5"))?;
        let (rate, wait) = (find(&text, "tps")?, find(&text, "latency average")?);
        println!("Postgres, {clients:2} clients {:>9} indexed reads a second, {wait:.2} ms each", nice(rate));
    }
    for clients in [1, 50] {
        //@ redis-benchmark comes with Redis and sends small GET requests.
        let text = out(&format!("redis-benchmark -p {redis_port} -t get -n 200000 -c {clients} --csv"))?;
        let last = text.lines().last().unwrap_or_default();
        let rate = last.split(',').nth(1).unwrap_or_default().trim_matches('"').parse()?;
        println!("Redis,    {clients:2} clients {:>9} reads a second", nice(rate));
    }
    Ok(())
}
