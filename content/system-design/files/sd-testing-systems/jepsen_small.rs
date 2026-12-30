// 6.9 Testing distributed systems
// Program "jepsen_small" in Rust, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a project with cargo new demo and run cargo add rand in it.
// Save the file as src/main.rs and run it with cargo run.

// The method of Jepsen in small: a real process, a saboteur with kill -9, a history, and an examiner.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use std::collections::BTreeSet;
use std::fs::{self, OpenOptions};
use std::io::{self, BufRead, BufReader, Write};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::{env, error::Error, path::Path};

type Res<T> = Result<T, Box<dyn Error>>;

fn store(path: &Path, mode: &str) -> io::Result<()> {
    let mut f = OpenOptions::new().create(true).append(true).open(path)?;
    let mut waiting: Vec<String> = Vec::new();
    for line in io::stdin().lines() {
        let line = line?;
        let number = line.strip_prefix("add ");
        waiting.extend(number.map(|n| format!("{n}\n")));
        if number.is_none() || mode == "late" || waiting.len() == 5 {
            f.write_all(waiting.concat().as_bytes())?; // late: write first, confirm afterwards
            waiting.clear();
        }
        match number {
            Some(_) => println!("ok"),
            None => println!("{}", fs::read_to_string(path)?.lines().collect::<Vec<_>>().join(",")),
        }
    }
    Ok(())
}

struct Process {
    child: Child,
    stdin: ChildStdin,
    answers: BufReader<ChildStdout>,
}

fn start(path: &Path, mode: &str) -> Res<Process> {
    let mut child = Command::new(env::current_exe()?)
        .arg(path)
        .arg(mode)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let stdin = child.stdin.take().ok_or("no stdin")?;
    let answers = BufReader::new(child.stdout.take().ok_or("no stdout")?);
    Ok(Process { child, stdin, answers })
}

impl Process {
    fn say(&mut self, text: &str) -> io::Result<String> {
        writeln!(self.stdin, "{text}")?;
        let mut answer = String::new();
        self.answers.read_line(&mut answer)?;
        Ok(answer.trim().to_string())
    }
}

type History = Vec<(u32, String)>;

fn test(mode: &str, seed: u64) -> Res<(History, BTreeSet<u32>)> {
    let mut rng = StdRng::seed_from_u64(seed);
    let folder = env::temp_dir().join(format!("store-{}-{mode}", std::process::id()));
    fs::create_dir_all(&folder)?;
    let path = folder.join("store.txt");
    let (mut p, mut history) = (start(&path, mode)?, History::new());
    for n in 1..=100 {
        if rng.random_bool(0.05) {
            writeln!(p.stdin, "add {n}")?; // the saboteur
            p.child.kill()?; // no goodbye, the process is gone
            p.child.wait()?;
            history.push((n, "unknown".to_string())); // we do not know, and we say so
            p = start(&path, mode)?;
        } else {
            history.push((n, p.say(&format!("add {n}"))?));
        }
    }
    let last = p.say("read")?.split(',').map(str::parse).collect::<Result<_, _>>()?;
    drop(p.stdin); // the store sees the end of its input and stops
    p.child.wait()?;
    fs::remove_dir_all(folder)?;
    Ok((history, last))
}

#[derive(Debug)]
#[allow(dead_code)] // the fields are only printed
struct Verdict {
    confirmed: usize,
    unknown: usize,
    lost: Vec<u32>,
    invented: Vec<u32>,
}

fn examine(history: &History, last: &BTreeSet<u32>) -> Verdict {
    let with = |wanted| history.iter().filter(|(_, answer)| answer == wanted).map(|(n, _)| *n).collect::<BTreeSet<u32>>();
    let (ok, unknown) = (with("ok"), with("unknown"));
    Verdict {
        confirmed: ok.len(),
        unknown: unknown.len(),
        lost: ok.difference(last).copied().collect(),
        invented: last.iter().filter(|n| !ok.contains(n) && !unknown.contains(n)).copied().collect(),
    }
}

fn main() -> Res<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    if let [path, mode] = args.as_slice() {
        return Ok(store(Path::new(path), mode)?);
    }
    for mode in ["early", "late"] {
        let (history, last) = test(mode, 7)?;
        println!("{mode} {:?}", examine(&history, &last));
    }
    Ok(())
}
