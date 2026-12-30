//@note The program starts itself again as the store. The method kill of Rust sends the same signal as kill -9.
//@varies The random numbers are others than those of Python, so the saboteur strikes at other places and the counts differ. The verdict is the same, the early store loses confirmed numbers and the late one loses none.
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
        //@ Late: write each number before the ok. Early: collect five first.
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
        //@ In five of a hundred cases the saboteur strikes in the middle of a request.
        if rng.random_bool(0.05) {
            writeln!(p.stdin, "add {n}")?; // the saboteur
            p.child.kill()?; // no goodbye, the process is gone
            p.child.wait()?;
            //@ The honest third answer.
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
        //@ Confirmed and not there. This is the broken promise.
        lost: ok.difference(last).copied().collect(),
        //@ There, although nobody ever sent it.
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
