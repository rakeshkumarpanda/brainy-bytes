//@note A worker is this same program, started as a second process with std::process::Command. Its standard input and output are the line to the coordinator, one short text for each message. One thread for each worker listens and puts what it hears into a channel. The checksum crc32 is written out, and most programs take it from the crate crc32fast.
//@varies The random numbers are others than those of Python, so the words are counted a little differently and the conclusion is the same.
// A small MapReduce with real processes and real files. Two workers die in the middle.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use std::collections::{BTreeMap, VecDeque};
use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{self, ChildStdin, Command, Stdio};
use std::sync::mpsc::{Receiver, Sender, channel};
use std::time::{Duration, Instant};
use std::{env, error::Error, fs, io, thread};

const REDUCERS: usize = 3;
const LEASE: Duration = Duration::from_secs(1); // after this time a silent worker counts as dead

type Res<T> = Result<T, Box<dyn Error>>;
type Counts = BTreeMap<String, u32>;

fn crc32(text: &str) -> u32 {
    let mut sum = u32::MAX;
    for byte in text.bytes() {
        sum ^= u32::from(byte);
        for _ in 0..8 {
            sum = (sum >> 1) ^ (if sum & 1 == 1 { 0xedb8_8320 } else { 0 });
        }
    }
    !sum
}

/// Read one piece of the text and sort its words into one file per reducer.
fn map_task(home: &Path, nr: usize) -> Res<()> {
    let mut buckets = [(); REDUCERS].map(|_| Counts::new());
    for word in fs::read_to_string(home.join(format!("in-{nr}")))?.split(' ') {
        //@ Every worker computes the same reducer for the same word.
        let bucket = &mut buckets[crc32(word) as usize % REDUCERS];
        *bucket.entry(word.to_string()).or_default() += 1; // a combiner: add up at once
    }
    for (r, bucket) in buckets.iter().enumerate() {
        save(home, &format!("mid-{nr}-{r}"), bucket)?;
    }
    Ok(())
}

/// Fetch the own part of every map result, bring equal words together and add them up.
//@ It gets the same bucket from every map task.
fn reduce_task(home: &Path, r: usize, maps: usize) -> Res<()> {
    let mut total = Counts::new();
    for nr in 0..maps {
        for (word, n) in load(home, &format!("mid-{nr}-{r}"))? {
            *total.entry(word).or_default() += n;
        }
    }
    save(home, &format!("out-{r}"), &total)
}

fn load(home: &Path, name: &str) -> Res<Counts> {
    Ok(serde_json::from_str(&fs::read_to_string(home.join(name))?)?)
}

fn save(home: &Path, name: &str, data: &Counts) -> Res<()> {
    let part = home.join(format!("{name}.{}", process::id()));
    fs::write(&part, serde_json::to_string(data)?)?;
    //@ The temporary file becomes the real one in a single step.
    fs::rename(&part, home.join(name))?; // the finished file appears in one moment
    Ok(())
}

fn worker(home: &Path, dies_at: Option<usize>) -> Res<()> {
    println!("give me work");
    for (done, line) in io::stdin().lines().enumerate() {
        let line = line?;
        let words: Vec<&str> = line.split(' ').collect();
        if Some(done) == dies_at {
            //@ The worker has taken a task and dies.
            process::exit(1); // took a task and says nothing any more
        }
        let (kind, nr, maps) = (words[0], words[1].parse()?, words[2].parse()?);
        if kind == "map" { map_task(home, nr)? } else { reduce_task(home, nr, maps)? }
        println!("{kind} {nr}\ngive me work");
    }
    Ok(()) // the coordinator has closed the line
}

/// Begins a worker process. Everything that it says arrives in the channel, with the number of the worker.
fn start(home: &Path, name: usize, dies_at: Option<usize>, inbox: Sender<(usize, String)>) -> Res<ChildStdin> {
    let mut command = Command::new(env::current_exe()?);
    command.arg(home).args(dies_at.map(|n| n.to_string()));
    let mut child = command.stdin(Stdio::piped()).stdout(Stdio::piped()).spawn()?;
    let out = child.stdout.take().ok_or("no output")?;
    //@ When a worker dies, its line ends here. Its task runs into the time limit, as with a machine that is only silent.
    thread::spawn(move || BufReader::new(out).lines().map_while(Result::ok).try_for_each(|text| inbox.send((name, text))));
    Ok(child.stdin.take().ok_or("no input")?)
}

fn coordinator(mut lines: Vec<ChildStdin>, inbox: Receiver<(usize, String)>, maps: usize) -> Res<u32> {
    let mut again = 0;
    let mut waiting = VecDeque::new();
    //@ The second phase begins only when the first is complete.
    for (kind, count) in [("map", maps), ("reduce", REDUCERS)] {
        let mut state: BTreeMap<usize, Option<Instant>> = (0..count).map(|nr| (nr, None)).collect(); // None = free, not there = done
        while !state.is_empty() {
            if let Ok((name, text)) = inbox.recv_timeout(Duration::from_millis(50)) {
                match text.split_once(' ') {
                    Some((done, nr)) if done == kind => {
                        state.remove(&nr.parse()?); // a second answer for the same task does no harm
                    }
                    _ => waiting.push_back(name),
                }
            }
            //@ Free are new tasks and those that were given out too long ago.
            for (nr, since) in state.iter_mut().filter(|(_, since)| since.is_none_or(|time| time.elapsed() > LEASE)) {
                let Some(name) = waiting.pop_front() else { break };
                again += u32::from(since.is_some());
                *since = Some(Instant::now());
                writeln!(lines[name], "{kind} {nr} {maps}")?;
            }
        }
    }
    Ok(again) // the lines are closed here, and the workers end
}

fn main() -> Res<()> {
    let args: Vec<String> = env::args().collect();
    if let Some(home) = args.get(1) {
        return worker(Path::new(home), args.get(2).map(|n| n.parse()).transpose()?);
    }
    let home: PathBuf = env::temp_dir().join(format!("mr-{}", process::id()));
    fs::create_dir(&home)?;
    let shares = [("tea", 40), ("rice", 25), ("salt", 12), ("milk", 10), ("dal", 7), ("ghee", 4), ("egg", 2)];
    let hundred: Vec<&str> = shares.iter().flat_map(|&(word, share)| vec![word; share]).collect();
    let mut rng = StdRng::seed_from_u64(7);
    let mut everything = Counts::new();
    for nr in 0..8 {
        let words: Vec<&str> = (0..20_000).map(|_| hundred[rng.random_range(0..100)]).collect();
        for word in &words {
            *everything.entry(word.to_string()).or_default() += 1;
        }
        fs::write(home.join(format!("in-{nr}")), words.join(" "))?;
    }
    //@ Which worker dies after how many finished tasks.
    let deaths = [None, Some(1), Some(2), None]; // worker 1 dies at its 2nd task, worker 2 at its 3rd
    let (sender, inbox) = channel();
    let lines = deaths.into_iter().enumerate().map(|(name, dies_at)| start(&home, name, dies_at, sender.clone()));
    let again = coordinator(lines.collect::<Res<_>>()?, inbox, 8)?;
    let mut result = Counts::new();
    for r in 0..REDUCERS {
        let part = load(&home, &format!("out-{r}"))?;
        println!("out-{r}: {part:?}");
        result.extend(part);
    }
    println!("tasks given out a second time: {again}");
    println!("words: {}  same as counting in one program: {}", result.values().sum::<u32>(), result == everything);
    fs::remove_dir_all(&home)?;
    Ok(())
}
