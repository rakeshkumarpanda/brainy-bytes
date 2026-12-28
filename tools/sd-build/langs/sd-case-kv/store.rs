//@note Each machine is this same program, started again with its name as an argument, so the six are real processes with memory of their own. A machine answers each question in a thread. The lock is held only while it looks at its own data, never while it waits for another machine. HTTP is written by hand on the socket, in a project the crates axum and reqwest do that.
// A small key value store: six real processes, three copies, two confirmations. We kill machines and look at what is lost.
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::error::Error;
use std::fs::{self, File, OpenOptions};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, Command};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, SystemTime, UNIX_EPOCH};
use std::{env, thread};

const N: usize = 3;
const W: usize = 2;
const R: usize = 2;
const NAMES: [&str; 6] = ["A", "B", "C", "D", "E", "F"];

type Res<T> = Result<T, Box<dyn Error>>;
type Ports = BTreeMap<String, u16>;

#[derive(Serialize, Deserialize, Clone, PartialEq)]
struct Version {
    seen: BTreeSet<String>, // the names of all versions behind it
    value: Vec<String>,
}

#[derive(Serialize, Deserialize, Clone)]
struct Note {
    owner: String,
    key: String,
    versions: Vec<Version>,
}

/// What one asks a machine. Fields that a question does not need stay empty.
#[derive(Serialize, Deserialize, Default)]
struct Question {
    key: String,
    owner: Option<String>, // the real owner of a copy, None if it is the machine itself
    versions: Vec<Version>,
    hints: bool,
    value: Vec<String>,
    context: BTreeSet<String>,
    strict: bool,
}

#[derive(Serialize, Deserialize)]
struct Stored {
    ok: bool,
    stored: Vec<String>,
}

/// Reads one request or one answer: its first line and its body.
fn read_message(line: &TcpStream) -> Res<(String, Vec<u8>)> {
    let mut reader = BufReader::new(line);
    let (mut first, mut length) = (String::new(), 0);
    reader.read_line(&mut first)?;
    loop {
        let mut header = String::new();
        reader.read_line(&mut header)?;
        if header.trim().is_empty() {
            break;
        }
        if let Some(value) = header.strip_prefix("Content-Length: ") {
            length = value.trim().parse()?;
        }
    }
    let mut body = vec![0; length];
    reader.read_exact(&mut body)?;
    Ok((first, body))
}

/// One message to one machine, an error if nobody answers.
fn call<T: DeserializeOwned>(port: u16, path: &str, question: &Question) -> Res<T> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    line.set_read_timeout(Some(Duration::from_secs(3)))?;
    let text = serde_json::to_string(question)?;
    write!(line, "POST {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: {}\r\n\r\n{text}", text.len())?;
    Ok(serde_json::from_slice(&read_message(&line)?.1)?)
}

/// Throws away every version that another one already knows.
fn merge(versions: &[Version]) -> Vec<Version> {
    let mut out: Vec<Version> = Vec::new();
    for v in versions {
        //@ A version is old if another one has seen everything that it has seen, and more.
        let old = versions.iter().any(|other| v.seen.is_subset(&other.seen) && v.seen != other.seen);
        if !old && !out.contains(v) {
            out.push(v.clone());
        }
    }
    out.sort_by(|a, b| a.value.cmp(&b.value));
    out
}

struct State {
    data: HashMap<String, Vec<Version>>,
    hints: BTreeMap<String, Vec<Note>>,
    diary: File,
}

struct Machine {
    me: String,
    ports: Ports,
    state: Mutex<State>,
}

impl Machine {
    fn new(me: &str, ports: Ports, folder: &Path) -> Res<Self> {
        let path = folder.join(format!("{me}.log"));
        //@ After a kill the diary on the disk is read again.
        let old = fs::read_to_string(&path).unwrap_or_default(); // no file: the first start
        let diary = OpenOptions::new().create(true).append(true).open(path)?;
        let state = Mutex::new(State { data: HashMap::new(), hints: BTreeMap::new(), diary });
        let machine = Machine { me: me.into(), ports, state };
        for line in old.lines() {
            machine.take(&mut machine.state(), serde_json::from_str(line)?);
        }
        Ok(machine)
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().expect("no thread panics while it holds the lock")
    }

    fn take(&self, state: &mut State, note: Note) {
        if note.owner == self.me {
            let mine = state.data.entry(note.key).or_default();
            *mine = merge(&[&mine[..], &note.versions[..]].concat());
        } else {
            //@ The note: for whom, which key, which versions.
            state.hints.entry(note.owner.clone()).or_default().push(note); // kept apart for its real owner
        }
    }

    fn keep(&self, note: Note) -> Res<()> {
        let mut state = self.state();
        writeln!(state.diary, "{}", serde_json::to_string(&note)?)?;
        //@ The value is forced to the disk before the machine says yes.
        state.diary.sync_all()?; // only now may we say yes
        self.take(&mut state, note);
        Ok(())
    }

    fn look(&self, q: &Question) -> Vec<Version> {
        let state = self.state();
        let mut found = state.data.get(&q.key).cloned().unwrap_or_default();
        if q.hints {
            let kept = state.hints.values().flatten().filter(|note| note.key == q.key);
            found.extend(kept.flat_map(|note| note.versions.clone()));
        }
        merge(&found)
    }

    /// Gives the kept copies to owners that are back.
    fn deliver(&self) -> Vec<String> {
        let open = self.state().hints.clone(); // a copy, so the lock is free while we wait for others
        let mut done = Vec::new();
        for (owner, notes) in open {
            let confirmed = notes.iter().all(|note| {
                let copy = Question { key: note.key.clone(), versions: note.versions.clone(), ..Default::default() };
                call::<Stored>(self.ports[&owner], "/copy", &copy).is_ok()
            });
            if confirmed && !notes.is_empty() {
                //@ A note is thrown away only after the owner has confirmed it.
                self.state().hints.entry(owner.clone()).or_default().drain(..notes.len());
                done.push(format!("{} gives {} to {owner}", self.me, notes.len()));
            }
        }
        done
    }

    fn get(&self, walk: &[&str], key: &str) -> Vec<Version> {
        let question = Question { key: key.into(), hints: true, ..Default::default() };
        let answers = walk.iter().filter_map(|name| call::<Vec<Version>>(self.ports[*name], "/look", &question).ok());
        //@ The first two machines on the walk that answer.
        merge(&answers.take(R).flatten().collect::<Vec<_>>())
    }

    fn put(&self, homes: &[&str], others: &[&str], q: Question) -> Res<Stored> {
        let mut seen = q.context;
        //@ The new version lists what the customer had seen, and adds its own name.
        seen.insert(format!("{}{}", self.me, SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos()));
        let mut copy = Question { key: q.key, versions: vec![Version { seen, value: q.value }], ..Default::default() };
        let mut others = others.iter();
        let mut stored = Vec::new();
        for home in homes {
            copy.owner = None;
            if call::<Stored>(self.ports[*home], "/copy", &copy).is_ok() {
                stored.push(home.to_string());
            //@ Strict: a silent home is not replaced.
            } else if !q.strict {
                // the owner is silent: the next machine keeps it with a note
                copy.owner = Some(home.to_string());
                if let Some(other) = others.find(|other| call::<Stored>(self.ports[**other], "/copy", &copy).is_ok()) {
                    stored.push(format!("{other} for {home}"));
                }
            }
        }
        Ok(Stored { ok: stored.len() >= W, stored })
    }

    fn answer(&self, path: &str, q: Question) -> Res<String> {
        let mut crc = flate2::Crc::new();
        crc.update(q.key.as_bytes());
        let mut walk = NAMES;
        walk.rotate_left(crc.sum() as usize % NAMES.len()); // here every machine has one piece of the ring
        let (homes, others) = walk.split_at(N);
        Ok(match path {
            "/copy" => {
                self.keep(Note { owner: q.owner.unwrap_or(self.me.clone()), key: q.key, versions: q.versions })?;
                serde_json::to_string(&Stored { ok: true, stored: vec![] })?
            }
            "/look" => serde_json::to_string(&self.look(&q))?,
            "/deliver" => serde_json::to_string(&self.deliver())?,
            "/homes" => serde_json::to_string(homes)?,
            "/get" => serde_json::to_string(&self.get(&walk, &q.key))?,
            _ => serde_json::to_string(&self.put(homes, others, q)?)?,
        })
    }

    fn serve(&self, mut line: TcpStream) -> Res<()> {
        let (first, body) = read_message(&line)?;
        let text = self.answer(first.split(' ').nth(1).unwrap_or("/"), serde_json::from_slice(&body)?)?;
        write!(line, "HTTP/1.1 200 OK\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{text}", text.len())?;
        Ok(())
    }
}

const KEY: &str = "cart:mia";

/// Starts the machines, kills some and talks to them.
struct Shop {
    ports: Ports,
    machines: HashMap<String, Child>,
    folder: PathBuf,
    front: String, // the machine that we talk to
}

impl Shop {
    fn start(&mut self, name: &str) -> Res<()> {
        let ports = serde_json::to_string(&self.ports)?;
        let machine = Command::new(env::current_exe()?).args([name, &ports]).arg(&self.folder).spawn()?;
        self.machines.insert(name.into(), machine);
        while call::<Vec<Version>>(self.ports[name], "/look", &Question::default()).is_err() {
            thread::sleep(Duration::from_millis(50));
        }
        Ok(())
    }

    fn kill(&mut self, name: &str) -> Res<()> {
        if let Some(machine) = self.machines.get_mut(name) {
            //@ A hard kill. The process cannot save anything any more.
            machine.kill()?;
            machine.wait()?;
        }
        Ok(())
    }

    fn put(&self, value: &[&str], context: &BTreeSet<String>, strict: bool) -> Res<String> {
        let value = value.iter().map(|word| word.to_string()).collect();
        let question = Question { key: KEY.into(), value, context: context.clone(), strict, ..Default::default() };
        Ok(serde_json::to_string(&call::<Stored>(self.ports[&self.front], "/put", &question)?)?)
    }

    fn ask<T: DeserializeOwned>(&self, name: &str, path: &str) -> Res<T> {
        call(self.ports[name], path, &Question { key: KEY.into(), ..Default::default() })
    }

    fn held(&self, homes: &[String]) -> Res<String> {
        let mut parts = Vec::new();
        for name in homes {
            parts.push(format!("{name}: {:?}", values(&self.ask::<Vec<Version>>(name, "/look")?)));
        }
        Ok(format!("{{{}}}", parts.join(", ")))
    }

    fn run(&mut self) -> Res<()> {
        for name in NAMES {
            self.start(name)?;
        }
        let homes: Vec<String> = self.ask("A", "/homes")?;
        // we always talk to a machine that will not be killed
        self.front = NAMES.iter().find(|name| !homes.contains(&name.to_string())).ok_or("no machine is left")?.to_string();
        println!("homes of {KEY} are {homes:?} and we talk to {}", self.front);
        println!("put tea:              {}", self.put(&["tea"], &BTreeSet::new(), false)?);
        let context = self.ask::<Vec<Version>>(&self.front, "/get")?.remove(0).seen;

        self.kill(&homes[0])?;
        self.kill(&homes[1])?;
        println!("\n{} and {} are killed", homes[0], homes[1]);
        println!("strict put:           {}", self.put(&["tea", "salt"], &context, true)?);
        println!("put tea and milk:     {}", self.put(&["tea", "milk"], &context, false)?);
        let both: Vec<Version> = self.ask(&self.front, "/get")?;
        println!("get:                  {:?}", values(&both));
        let union: BTreeSet<&str> = both.iter().flat_map(|v| &v.value).map(String::as_str).collect();
        let seen: BTreeSet<String> = both.iter().flat_map(|v| v.seen.clone()).collect();
        //@ The union, with the packet of everything the shop had seen.
        println!("put the union:        {}", self.put(&union.into_iter().collect::<Vec<_>>(), &seen, false)?);
        println!("get:                  {:?}", values(&self.ask::<Vec<Version>>(&self.front, "/get")?));

        self.start(&homes[0])?;
        self.start(&homes[1])?;
        println!("\n{} and {} are back", homes[0], homes[1]);
        println!("what the homes hold:  {}", self.held(&homes)?);
        let mut deliveries: Vec<String> = Vec::new();
        for name in NAMES {
            deliveries.extend(self.ask::<Vec<String>>(name, "/deliver")?);
        }
        println!("delivery:             {deliveries:?}");
        println!("what the homes hold:  {}", self.held(&homes)?);
        Ok(())
    }
}

/// Whatever happens, no machine stays behind.
impl Drop for Shop {
    fn drop(&mut self) {
        for machine in self.machines.values_mut() {
            let _ = machine.kill();
            let _ = machine.wait();
        }
    }
}

fn values(versions: &[Version]) -> Vec<&Vec<String>> {
    versions.iter().map(|v| &v.value).collect()
}

fn main() -> Res<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    if let [me, ports, folder] = &args[..] {
        // this process is one of the six machines
        let machine = Arc::new(Machine::new(me, serde_json::from_str(ports)?, Path::new(folder))?);
        for line in TcpListener::bind(("127.0.0.1", machine.ports[me]))?.incoming().flatten() {
            let machine = Arc::clone(&machine);
            thread::spawn(move || {
                if let Err(e) = machine.serve(line) {
                    eprintln!("{e}");
                }
            });
        }
        return Ok(());
    }
    let mut ports = Ports::new();
    for name in NAMES {
        ports.insert(name.into(), TcpListener::bind(("127.0.0.1", 0))?.local_addr()?.port()); // a free port
    }
    let folder = env::temp_dir().join(format!("store-{}", std::process::id()));
    fs::create_dir(&folder)?;
    Shop { ports, machines: HashMap::new(), folder: folder.clone(), front: String::new() }.run()?;
    fs::remove_dir_all(folder)?;
    Ok(())
}
