//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed. The method for the election is called startElection, because setTimeout is something else in JavaScript.
//@varies The storms use the random numbers of TypeScript and not those of Python, so the number in the last line is another one. The first six lines and the 0 are the same.
// Raft on one page: votes, copying the log, and a test that breaks everything it can.
type Entry = { term: number; value: number };

class Server {
  readonly name: number;
  up = true;
  term = 0;
  vote: number | null = null;
  leader = false;
  log: Entry[] = [];
  commit = 0;                                  // so many entries are confirmed

  constructor(name: number) {
    this.name = name;
  }
}

/** Is the last entry of a newer than the one of b? The term counts first, and then the length. */
function isNewer(a: Entry[], b: Entry[]): boolean {
  const termA = a.at(-1)?.term ?? 0, termB = b.at(-1)?.term ?? 0;
  return termA !== termB ? termA > termB : a.length > b.length;
}

const same = (a: Entry, b: Entry): boolean => a.term === b.term && a.value === b.value;

class Cluster {
  readonly careful: boolean;
  readonly servers = [1, 2, 3, 4, 5].map(name => new Server(name));
  side = [0, 0, 0, 0, 0];                      // servers with the same number can talk to each other
  told: number[] = [];

  constructor(careful = true) {
    this.careful = careful;
  }

  /** The servers that a can talk to, a itself included. */
  reach(a: Server): Server[] {
    return this.servers.filter(b => a.up && b.up && this.side[a.name - 1] === this.side[b.name - 1]);
  }

  startElection(n: number): void {
    const c = this.servers[n - 1];
    if (!c.up || c.leader) return;
    c.term += 1;
    c.vote = n;
    let votes = 0;
    for (const v of this.reach(c)) {
      if (v.term > c.term) {                   // somebody is further ahead: give up
        c.term = v.term;
        c.vote = null;
        return;
      }
      if (v.term < c.term) {
        v.term = c.term;
        v.vote = null;
        v.leader = false;
      }
      if ((v.vote === null || v.vote === n) && (!this.careful || !isNewer(v.log, c.log))) {
        v.vote = n;
        votes += 1;
      }
    }
    if (votes >= 3) {
      c.leader = true;
      this.copy(c);
    }
  }

  /** The leader sends its log. A follower keeps the common part and takes over the rest. */
  copy(l: Server): void {
    const have: Server[] = [];
    for (const f of this.reach(l)) {
      if (f.term > l.term) {
        l.term = f.term;
        l.vote = null;
        l.leader = false;
        return;
      }
      if (f !== l) {
        f.term = l.term;
        f.leader = false;
        let common = 0;
        while (common < Math.min(f.log.length, l.log.length) && same(f.log[common], l.log[common])) common += 1;
        if (common < l.log.length) f.log = [...f.log.slice(0, common), ...l.log.slice(common)];
      }
      have.push(f);
    }
    if (have.length >= 3 && l.log.at(-1)?.term === l.term) {
      for (const { value } of l.log.slice(l.commit)) this.told.push(value);    // only now the client hears ok
      for (const f of have) f.commit = l.log.length;
    }
  }

  /** A client writes a value, at the newest leader or at a certain one. */
  set(value: number, at?: number): void {
    const leaders = this.servers.filter(s => s.leader && s.up && (at === undefined || at === s.name));
    if (leaders.length === 0) return;
    const l = leaders.reduce((best, s) => (s.term > best.term ? s : best));
    l.log.push({ term: l.term, value });
    this.copy(l);
  }

  /** Is there a position at which two servers have carried out different values? */
  broken(): boolean {
    for (let i = 0; i < Math.max(...this.servers.map(s => s.commit)); i++) {
      const done = this.servers.filter(s => s.commit > i && s.log.length > i).map(s => s.log[i]);
      if (done.some(entry => !same(entry, done[0]))) return true;
    }
    return false;
  }
}

function show(c: Cluster, text: string): void {
  const logs = c.servers.map(s => `S${s.name}${s.leader ? "*" : " "}${s.log.map(e => e.value).join("").padEnd(4)}`);
  console.log(`${text.padEnd(28)} ${logs.join("  ")}   told: [${c.told.join(", ")}]`);
}

const c = new Cluster();
c.startElection(1);                    show(c, "server 1 is elected");
c.set(5);                              show(c, "a client writes 5");
c.side = [1, 1, 0, 0, 0];
c.set(7, 1);                           show(c, "cut 1 2 | 3 4 5, write 7");
c.startElection(3);                    show(c, "server 3 is elected");
c.set(8, 3);                           show(c, "a client writes 8");
c.side = [0, 0, 0, 0, 0];
c.copy(c.servers[2]);                  show(c, "the line is back");

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

function storm(seed: number, careful: boolean): boolean {
  const random = mulberry32(seed), c = new Cluster(careful);
  for (let step = 0; step < 60; step++) {
    const what = random(), n = 1 + Math.floor(random() * 5), server = c.servers[n - 1];
    if (what < 0.35) c.set(step);
    else if (what < 0.6) c.startElection(n);
    else if (what < 0.75) c.side = c.side.map(() => Math.floor(random() * 2));
    else if (what < 0.85) server.up = server.leader = false;
    else server.up = true;
    if (c.broken()) return true;
  }
  return false;
}

console.log();
for (const careful of [true, false]) {
  let bad = 0;
  for (let seed = 0; seed < 2000; seed++) if (storm(seed, careful)) bad += 1;
  console.log(careful ? "voters compare logs:" : "voters do not look: ", bad, "of 2000 storms ended with two truths");
}
