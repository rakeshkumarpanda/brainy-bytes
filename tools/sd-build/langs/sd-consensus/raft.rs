//@note The method timeout is called start_election here. The servers point to each other by their place in the list and not by references, because Rust allows only one place at a time that may change a value.
//@varies The storms use other random numbers than those of Python, so the number in the last line is another one. The first six lines and the 0 are the same.
// Raft on one page: votes, copying the log, and a test that breaks everything it can.
#[derive(Clone, Copy, PartialEq)]
struct Entry {
    term: u32,
    value: u32,
}

#[derive(Clone, Default)]
struct Server {
    down: bool,
    leader: bool,
    term: u32,
    vote: Option<usize>,
    log: Vec<Entry>,
    commit: usize, // so many entries are confirmed
}

impl Server {
    /// The term of the last entry and the length. A log with a larger pair is newer.
    fn newest(&self) -> (u32, usize) {
        (self.log.last().map_or(0, |e| e.term), self.log.len())
    }
}

struct Cluster {
    s: Vec<Server>, // server 1 is at place 0
    careful: bool,
    side: [u64; 5], // servers with the same number can talk to each other
    told: Vec<u32>,
}

impl Cluster {
    fn new(careful: bool) -> Self {
        Cluster { s: vec![Server::default(); 5], careful, side: [0; 5], told: vec![] }
    }

    /// The servers that a can talk to, a itself included.
    fn reach(&self, a: usize) -> Vec<usize> {
        (0..5).filter(|&b| !self.s[a].down && !self.s[b].down && self.side[a] == self.side[b]).collect()
    }

    fn start_election(&mut self, c: usize) {
        if self.s[c].down || self.s[c].leader {
            return;
        }
        self.s[c].term += 1;
        self.s[c].vote = Some(c);
        let (term, newest) = (self.s[c].term, self.s[c].newest());
        let mut votes = 0;
        for i in self.reach(c) {
            let v = &mut self.s[i];
            if v.term > term {
                // somebody is further ahead: give up
                let ahead = v.term;
                self.s[c].term = ahead;
                self.s[c].vote = None;
                return;
            }
            if v.term < term {
                v.term = term;
                v.vote = None;
                v.leader = false;
            }
            if v.vote.is_none_or(|x| x == c) && (newest >= v.newest() || !self.careful) {
                v.vote = Some(c);
                votes += 1;
            }
        }
        if votes >= 3 {
            self.s[c].leader = true;
            self.copy(c);
        }
    }

    /// The leader sends its log. A follower keeps the common part and takes over the rest.
    fn copy(&mut self, l: usize) {
        let (term, log) = (self.s[l].term, self.s[l].log.clone());
        let have = self.reach(l);
        for &i in &have {
            let f = &mut self.s[i];
            if f.term > term {
                let ahead = f.term;
                self.s[l].term = ahead;
                self.s[l].vote = None;
                self.s[l].leader = false;
                return;
            }
            if i != l {
                f.term = term;
                f.leader = false;
                let same = f.log.iter().zip(&log).take_while(|(a, b)| a == b).count();
                if same < log.len() {
                    f.log.truncate(same);
                    f.log.extend(&log[same..]);
                }
            }
        }
        if have.len() >= 3 && log.last().is_some_and(|e| e.term == term) {
            self.told.extend(log[self.s[l].commit..].iter().map(|e| e.value)); // only now the client hears ok
            for i in have {
                self.s[i].commit = log.len();
            }
        }
    }

    /// A client writes a value, at the newest leader or at a certain one.
    fn set(&mut self, value: u32, at: Option<usize>) {
        let leaders = (0..5).filter(|&i| self.s[i].leader && !self.s[i].down && at.is_none_or(|x| x == i));
        if let Some(l) = leaders.max_by_key(|&i| self.s[i].term) {
            let term = self.s[l].term;
            self.s[l].log.push(Entry { term, value });
            self.copy(l);
        }
    }

    /// Is there a position at which two servers have carried out different values?
    fn broken(&self) -> bool {
        self.s.iter().any(|a| {
            self.s.iter().any(|b| {
                let both = a.commit.min(b.commit);
                a.log.iter().zip(&b.log).take(both).any(|(x, y)| x != y)
            })
        })
    }

    fn show(&self, text: &str) {
        let mut logs = vec![];
        for (i, x) in self.s.iter().enumerate() {
            let values: String = x.log.iter().map(|e| e.value.to_string()).collect();
            logs.push(format!("S{}{}{values:4}", i + 1, if x.leader { '*' } else { ' ' }));
        }
        println!("{text:28} {}   told: {:?}", logs.join("  "), self.told);
    }
}

/// A small random generator with a seed, called SplitMix64.
struct Random(u64);

impl Random {
    /// A number from 0 to n - 1.
    fn below(&mut self, n: u64) -> u64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        (z ^ (z >> 31)) % n
    }
}

fn storm(seed: u64, careful: bool) -> bool {
    let (mut random, mut c) = (Random(seed), Cluster::new(careful));
    for step in 0..60 {
        let (what, n) = (random.below(100), random.below(5) as usize);
        match what {
            0..35 => c.set(step, None),
            35..60 => c.start_election(n),
            60..75 => c.side = c.side.map(|_| random.below(2)),
            75..85 => {
                c.s[n].down = true;
                c.s[n].leader = false;
            }
            _ => c.s[n].down = false,
        }
        if c.broken() {
            return true;
        }
    }
    false
}

fn main() {
    let mut c = Cluster::new(true);
    c.start_election(0);
    c.show("server 1 is elected");
    c.set(5, None);
    c.show("a client writes 5");
    c.side = [1, 1, 0, 0, 0];
    c.set(7, Some(0));
    c.show("cut 1 2 | 3 4 5, write 7");
    c.start_election(2);
    c.show("server 3 is elected");
    c.set(8, Some(2));
    c.show("a client writes 8");
    c.side = [0; 5];
    c.copy(2);
    c.show("the line is back");

    println!();
    for careful in [true, false] {
        let bad = (0..2000).filter(|&seed| storm(seed, careful)).count();
        let name = if careful { "voters compare logs:" } else { "voters do not look: " };
        println!("{name} {bad} of 2000 storms ended with two truths");
    }
}
