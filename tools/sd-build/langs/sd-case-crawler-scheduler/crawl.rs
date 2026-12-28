//@note All that belongs to one site stands in one struct: its queue, its rules and its pause. HTTP is written by hand on a socket, in a project the crates axum and reqwest do that, the crate url takes addresses apart, and there are crates for robots.txt. Our reader knows only the rule Disallow for all robots.
// A small but complete crawler. The four sites are served by a real web server in this program, which keeps its own diary.
use sha2::{Digest, Sha256};
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap, HashSet, VecDeque};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use std::{env, error::Error, io, thread};

/// The visits as the web server sees them: site, path, time.
type Diary = Arc<Mutex<Vec<(String, String, Instant)>>>;

fn answer(site: &str, path: &str) -> (u16, String) {
    let text = match (site, path) {
        //@ The broken site cannot even tell us its rules.
        ("down.example", "/robots.txt") => return (503, String::new()),
        ("tea.example", "/robots.txt") => "User-agent: *\nDisallow: /basket\n",
        (_, "/robots.txt") => "",
        ("tea.example", "/") => "/green /black http://news.example/ /basket",
        ("tea.example", "/green" | "/print/green") => "tea is green /",
        ("tea.example", "/black") => "tea is black /",
        ("tea.example", "/basket") => "private",
        ("news.example", "/") => "/today http://tea.example/print/green http://cal.example/2026",
        ("news.example", "/today") => "rain /",
        //@ A trap: each page has a link to the next day, for ever.
        ("cal.example", day) => return (200, format!("nothing on this day /{}", day[1..].parse().unwrap_or(0) + 1)),
        _ => return (404, String::new()),
    };
    (200, text.to_string())
}

fn serve(mut line: TcpStream, diary: &Diary) -> io::Result<()> {
    let mut lines = BufReader::new(line.try_clone()?).lines();
    let first = lines.next().unwrap_or(Ok(String::new()))?;
    let path = first.split(' ').nth(1).unwrap_or("/");
    let mut site = String::new();
    for header in lines {
        let header = header?;
        if header.is_empty() {
            break;
        }
        if let Some(host) = header.strip_prefix("Host: ") {
            site = host.to_string();
        }
    }
    diary.lock().expect("no thread panics").push((site.clone(), path.to_string(), Instant::now()));
    let (status, text) = answer(&site, path);
    write!(line, "HTTP/1.1 {status} \r\nContent-Length: {}\r\nConnection: close\r\n\r\n{text}", text.len())
}

const GAP: Duration = Duration::from_millis(100); // between two visits
//@ A limit for each site, the only thing that helps against traps.
const LIMIT: u32 = 8; // pages for each site

#[derive(Default)]
struct Site {
    queue: VecDeque<String>,        // paths
    rest: Option<Instant>,          // may be asked again from this moment on
    forbidden: Option<Vec<String>>, // the beginnings of forbidden paths, None: not asked yet
    count: u32,
    in_heap: bool,
}

#[derive(Default, Debug)]
struct Notes {
    page: u32,
    same_content: u32,
    forbidden: u32,
    site_limit: u32,
    error: u32,
}

#[derive(Default)]
struct Crawler {
    port: u16,
    sites: HashMap<String, Site>,
    heap: BinaryHeap<Reverse<(Instant, String)>>, // Reverse: the smallest time comes out first
    seen: HashSet<String>,
    prints: HashSet<String>,
    notes: Notes,
}

impl Crawler {
    fn add(&mut self, url: &str) {
        if !self.seen.insert(url.to_string()) {
            return;
        }
        let (name, path) = url.trim_start_matches("http://").split_once('/').unwrap_or((url, ""));
        let site = self.sites.entry(name.to_string()).or_default();
        site.queue.push_back(format!("/{path}"));
        if !site.in_heap {
            site.in_heap = true;
            let ready = site.rest.unwrap_or_else(Instant::now); // a site that rests keeps its rest
            self.heap.push(Reverse((ready, name.to_string())));
        }
    }

    fn fetch(&self, name: &str, path: &str) -> Result<(u16, String), Box<dyn Error>> {
        let mut line = TcpStream::connect(("127.0.0.1", self.port))?;
        line.set_read_timeout(Some(Duration::from_secs(5)))?;
        write!(line, "GET {path} HTTP/1.1\r\nHost: {name}\r\nUser-Agent: TeaBot\r\n\r\n")?;
        let mut answer = String::new();
        line.read_to_string(&mut answer)?;
        let (head, text) = answer.split_once("\r\n\r\n").ok_or("no answer")?;
        let status = head.split(' ').nth(1).ok_or("no status")?.parse()?;
        Ok((status, text.to_string()))
    }

    /// Fetches one page and puts its links into the queues.
    fn read_page(&mut self, name: &str, path: &str) -> Result<(), Box<dyn Error>> {
        let (status, text) = self.fetch(name, path)?;
        //@ The check number of the content finds copies under other addresses.
        let mark = hex::encode(Sha256::digest(&text));
        if status != 200 {
            self.notes.error += 1;
        } else if !self.prints.insert(mark) {
            self.notes.same_content += 1;
        } else {
            self.notes.page += 1;
            for word in text.split_whitespace() {
                if word.starts_with("http://") {
                    self.add(word);
                } else if word.starts_with('/') {
                    self.add(&format!("http://{name}{word}"));
                }
            }
        }
        Ok(())
    }

    /// Makes one visit to a site and says whether there was something to ask for.
    fn visit(&mut self, name: &str) -> Result<bool, Box<dyn Error>> {
        let site = self.sites.entry(name.to_string()).or_default();
        let Some(forbidden) = site.forbidden.clone() else {
            // the first visit reads the house rules
            let (status, text) = self.fetch(name, "/robots.txt")?;
            let rules = text.lines().filter_map(|line| line.strip_prefix("Disallow: ")).map(String::from).collect();
            let site = self.sites.entry(name.to_string()).or_default();
            //@ A server error means that everything is forbidden.
            site.forbidden = Some(if status >= 500 { vec!["/".into()] } else { rules });
            return Ok(true);
        };
        while let Some(path) = site.queue.pop_front() {
            if forbidden.iter().any(|start| path.starts_with(start)) {
                self.notes.forbidden += 1;
            } else if site.count >= LIMIT {
                self.notes.site_limit += 1;
            } else {
                site.count += 1;
                self.read_page(name, &path)?;
                return Ok(true);
            }
        }
        Ok(false)
    }

    fn run(&mut self) -> Result<(), Box<dyn Error>> {
        //@ The heap gives the site that may be asked first.
        while let Some(Reverse((ready, name))) = self.heap.pop() {
            thread::sleep(ready.saturating_duration_since(Instant::now()));
            let asked = self.visit(&name)?;
            let site = self.sites.entry(name.clone()).or_default();
            site.in_heap = asked; // when nothing is left, the site leaves the heap
            if asked {
                //@ The pause begins again after each fetch.
                let ready = Instant::now() + GAP;
                site.rest = Some(ready);
                self.heap.push(Reverse((ready, name)));
            }
        }
        Ok(())
    }
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    let diary = Diary::default();
    let pen = Arc::clone(&diary);
    thread::spawn(move || {
        for line in listener.incoming().flatten() {
            if let Err(e) = serve(line, &pen) {
                eprintln!("{e}");
            }
        }
    });
    let mut crawler = Crawler { port, ..Default::default() };
    crawler.add("http://tea.example/");
    crawler.add("http://down.example/");
    crawler.run()?;

    println!("result: {:?}", crawler.notes);
    let mut counts: Vec<_> = crawler.sites.iter().filter(|(_, site)| site.count > 0).map(|(name, site)| format!("{name}: {}", site.count)).collect();
    counts.sort();
    println!("pages fetched for each site: {{{}}}", counts.join(", "));
    let diary = diary.lock().expect("no thread panics");
    let mut last = HashMap::new();
    let gaps = diary.iter().filter_map(|(site, _, time)| last.insert(site, *time).map(|before| *time - before));
    println!("the web server says: shortest pause for one site at least 0.1 s: {}", gaps.min() >= Some(GAP));
    println!(
        "the web server says: visits to /basket: {}   visits to down.example besides robots.txt: {}",
        diary.iter().filter(|(_, path, _)| path == "/basket").count(),
        diary.iter().filter(|(site, path, _)| site == "down.example" && path != "/robots.txt").count()
    );
    Ok(())
}
