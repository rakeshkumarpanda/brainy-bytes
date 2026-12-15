# Designing data structures: a token bucket rate limiter, a sliding window hit counter, consistent hashing,
# a min stack, a round robin iterator and a ring buffer. LRU and LFU caches are in Special structures.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('tokenbucket', py=r'''
class TokenBucket:
    def __init__(self, capacity, rate):
        self.capacity, self.rate = capacity, rate   # bucket size, tokens added per second
        self.tokens, self.last = capacity, 0.0      # start full

    def allow(self, now):
        # top up for the time that has passed, but never above the capacity
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1                 # each request spends one token
            return True
        return False


bucket = TokenBucket(3, 1)
for now in [0, 0, 0, 0, 1, 1, 2.5, 5]:
    ok = bucket.allow(now)
    print(f"t={now:.1f}s  {'allowed' if ok else 'denied '}  tokens left {bucket.tokens:.1f}")
''', js=r'''
class TokenBucket {
  constructor(capacity, rate) {
    this.capacity = capacity; this.rate = rate;   // bucket size, tokens added per second
    this.tokens = capacity; this.last = 0;        // start full
  }
  allow(now) {
    // top up for the time that has passed, but never above the capacity
    this.tokens = Math.min(this.capacity, this.tokens + (now - this.last) * this.rate);
    this.last = now;
    if (this.tokens >= 1) { this.tokens -= 1; return true; }   // each request spends one token
    return false;
  }
}

const bucket = new TokenBucket(3, 1);
for (const now of [0, 0, 0, 0, 1, 1, 2.5, 5]) {
  const ok = bucket.allow(now);
  console.log(`t=${now.toFixed(1)}s  ${ok ? "allowed" : "denied "}  tokens left ${bucket.tokens.toFixed(1)}`);
}
''', java=r'''
public class RateLimiter {
    static class TokenBucket {
        double capacity, rate, tokens, last;         // bucket size, tokens per second, tokens now, last time

        TokenBucket(double capacity, double rate) { this.capacity = capacity; this.rate = rate; tokens = capacity; last = 0; }

        boolean allow(double now) {
            // top up for the time that has passed, but never above the capacity
            tokens = Math.min(capacity, tokens + (now - last) * rate);
            last = now;
            if (tokens >= 1) { tokens -= 1; return true; }   // each request spends one token
            return false;
        }
    }

    public static void main(String[] args) {
        TokenBucket bucket = new TokenBucket(3, 1);
        for (double now : new double[]{0, 0, 0, 0, 1, 1, 2.5, 5}) {
            boolean ok = bucket.allow(now);
            System.out.println(String.format("t=%.1fs  %s  tokens left %.1f", now, ok ? "allowed" : "denied ", bucket.tokens));
        }
    }
}
''', ts=r'''
class TokenBucket {
  capacity: number; rate: number; tokens: number; last: number;
  constructor(capacity: number, rate: number) {
    this.capacity = capacity; this.rate = rate;   // bucket size, tokens added per second
    this.tokens = capacity; this.last = 0;        // start full
  }
  allow(now: number): boolean {
    // top up for the time that has passed, but never above the capacity
    this.tokens = Math.min(this.capacity, this.tokens + (now - this.last) * this.rate);
    this.last = now;
    if (this.tokens >= 1) { this.tokens -= 1; return true; }   // each request spends one token
    return false;
  }
}

const bucket = new TokenBucket(3, 1);
for (const now of [0, 0, 0, 0, 1, 1, 2.5, 5]) {
  const ok = bucket.allow(now);
  console.log(`t=${now.toFixed(1)}s  ${ok ? "allowed" : "denied "}  tokens left ${bucket.tokens.toFixed(1)}`);
}
''')

t.code('hitcounter', py=r'''
from collections import deque


class HitCounter:
    def __init__(self, window):
        self.window, self.hits = window, deque()    # times of recent hits, oldest at the front

    def hit(self, t):
        self.hits.append(t)

    def count(self, t):
        while self.hits and self.hits[0] <= t - self.window:
            self.hits.popleft()              # too old: it fell out of the window
        return len(self.hits)


hc = HitCounter(10)
for t in [1, 2, 3, 10, 11, 12, 15, 25]:
    hc.hit(t)
    print(f"t={t}: {hc.count(t)} hits in the last 10 seconds, window {list(hc.hits)}")
''', js=r'''
class HitCounter {
  constructor(window) { this.window = window; this.hits = []; this.head = 0; }   // head marks the oldest
  hit(t) { this.hits.push(t); }
  count(t) {
    while (this.head < this.hits.length && this.hits[this.head] <= t - this.window) this.head++;   // too old
    return this.hits.length - this.head;
  }
}

const hc = new HitCounter(10);
for (const t of [1, 2, 3, 10, 11, 12, 15, 25]) {
  hc.hit(t);
  console.log(`t=${t}: ${hc.count(t)} hits in the last 10 seconds, window [${hc.hits.slice(hc.head).join(", ")}]`);
}
''', java=r'''
import java.util.*;

public class HitCounterDemo {
    static class HitCounter {
        int window;
        ArrayDeque<Integer> hits = new ArrayDeque<>();   // times of recent hits, oldest at the front

        HitCounter(int window) { this.window = window; }

        void hit(int t) { hits.addLast(t); }

        int count(int t) {
            while (!hits.isEmpty() && hits.peekFirst() <= t - window) hits.pollFirst();   // too old
            return hits.size();
        }
    }

    public static void main(String[] args) {
        HitCounter hc = new HitCounter(10);
        for (int t : new int[]{1, 2, 3, 10, 11, 12, 15, 25}) {
            hc.hit(t);
            System.out.println("t=" + t + ": " + hc.count(t) + " hits in the last 10 seconds, window " + hc.hits);
        }
    }
}
''', ts=r'''
class HitCounter {
  win: number; hits: number[]; head: number;
  constructor(win: number) { this.win = win; this.hits = []; this.head = 0; }   // head marks the oldest
  hit(t: number): void { this.hits.push(t); }
  count(t: number): number {
    while (this.head < this.hits.length && this.hits[this.head] <= t - this.win) this.head++;   // too old
    return this.hits.length - this.head;
  }
}

const hc = new HitCounter(10);
for (const t of [1, 2, 3, 10, 11, 12, 15, 25]) {
  hc.hit(t);
  console.log(`t=${t}: ${hc.count(t)} hits in the last 10 seconds, window [${hc.hits.slice(hc.head).join(", ")}]`);
}
''')

t.code('ring', py=r'''
from bisect import bisect_left


def h(s):                                    # a tiny hash onto a ring of 360 positions
    v = 0
    for ch in s:
        v = (v * 31 + ord(ch)) % 360
    return v


def build(servers):
    ring = sorted((h(f"{s}#{k}"), s) for s in servers for k in range(2))   # 2 virtual nodes each
    return ring


def owner(ring, key):
    i = bisect_left(ring, (h(key), ""))      # the first server clockwise from the key
    return ring[i % len(ring)][1]


keys = ["cat", "dog", "emu", "fox", "gnu", "hen"]
ring = build(["A", "B", "C"])
print("ring:", ring)
before = {k: owner(ring, k) for k in keys}
print("owners:", before)
ring = build(["A", "C"])                     # server B leaves
after = {k: owner(ring, k) for k in keys}
moved = [k for k in keys if before[k] != after[k]]
print("after B leaves:", after)
print("keys that moved:", moved, "(only B's keys)")
''', js=r'''
const h = s => {                              // a tiny hash onto a ring of 360 positions
  let v = 0;
  for (const ch of s) v = (v * 31 + ch.charCodeAt(0)) % 360;
  return v;
};

const build = servers => {
  const ring = [];
  for (const s of servers) for (let k = 0; k < 2; k++) ring.push([h(`${s}#${k}`), s]);   // 2 virtual nodes each
  return ring.sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1));
};

const owner = (ring, key) => {
  const x = h(key);
  let lo = 0, hi = ring.length;               // binary search: the first server clockwise from the key
  while (lo < hi) { const mid = (lo + hi) >> 1; if (ring[mid][0] < x) lo = mid + 1; else hi = mid; }
  return ring[lo % ring.length][1];
};

const show = o => `{${Object.entries(o).map(([k, v]) => `'${k}': '${v}'`).join(", ")}}`;
const keys = ["cat", "dog", "emu", "fox", "gnu", "hen"];
let ring = build(["A", "B", "C"]);
console.log("ring:", `[${ring.map(([p, s]) => `(${p}, '${s}')`).join(", ")}]`);
const before = Object.fromEntries(keys.map(k => [k, owner(ring, k)]));
console.log("owners:", show(before));
ring = build(["A", "C"]);                     // server B leaves
const after = Object.fromEntries(keys.map(k => [k, owner(ring, k)]));
console.log("after B leaves:", show(after));
console.log("keys that moved:", `[${keys.filter(k => before[k] !== after[k]).map(k => `'${k}'`).join(", ")}]`, "(only B's keys)");
''', java=r'''
import java.util.*;

public class ConsistentHashing {
    static int h(String s) {                         // a tiny hash onto a ring of 360 positions
        int v = 0;
        for (char ch : s.toCharArray()) v = (v * 31 + ch) % 360;
        return v;
    }

    static TreeMap<Integer, String> build(String... servers) {
        TreeMap<Integer, String> ring = new TreeMap<>();
        for (String s : servers) for (int k = 0; k < 2; k++) ring.put(h(s + "#" + k), s);   // 2 virtual nodes each
        return ring;
    }

    static String owner(TreeMap<Integer, String> ring, String key) {
        Map.Entry<Integer, String> e = ring.ceilingEntry(h(key));   // the first server clockwise from the key
        return (e != null ? e : ring.firstEntry()).getValue();
    }

    static String show(TreeMap<Integer, String> ring) {
        List<String> parts = new ArrayList<>();
        ring.forEach((p, s) -> parts.add("(" + p + ", '" + s + "')"));
        return parts.toString();
    }

    static String show(String[] keys, Map<String, String> o) {
        List<String> parts = new ArrayList<>();
        for (String k : keys) parts.add("'" + k + "': '" + o.get(k) + "'");
        return "{" + String.join(", ", parts) + "}";
    }

    public static void main(String[] args) {
        String[] keys = {"cat", "dog", "emu", "fox", "gnu", "hen"};
        TreeMap<Integer, String> ring = build("A", "B", "C");
        System.out.println("ring: " + show(ring));
        Map<String, String> before = new HashMap<>(), after = new HashMap<>();
        for (String k : keys) before.put(k, owner(ring, k));
        System.out.println("owners: " + show(keys, before));
        ring = build("A", "C");                      // server B leaves
        for (String k : keys) after.put(k, owner(ring, k));
        System.out.println("after B leaves: " + show(keys, after));
        List<String> moved = new ArrayList<>();
        for (String k : keys) if (!before.get(k).equals(after.get(k))) moved.add("'" + k + "'");
        System.out.println("keys that moved: " + moved + " (only B's keys)");
    }
}
''', ts=r'''
const h = (s: string): number => {            // a tiny hash onto a ring of 360 positions
  let v = 0;
  for (const ch of s) v = (v * 31 + ch.charCodeAt(0)) % 360;
  return v;
};

const build = (servers: string[]): [number, string][] => {
  const ring: [number, string][] = [];
  for (const s of servers) for (let k = 0; k < 2; k++) ring.push([h(`${s}#${k}`), s]);   // 2 virtual nodes each
  return ring.sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1));
};

const owner = (ring: [number, string][], key: string): string => {
  const x = h(key);
  let lo = 0, hi = ring.length;               // binary search: the first server clockwise from the key
  while (lo < hi) { const mid = (lo + hi) >> 1; if (ring[mid][0] < x) lo = mid + 1; else hi = mid; }
  return ring[lo % ring.length][1];
};

const show = (o: Record<string, string>): string => `{${Object.entries(o).map(([k, v]) => `'${k}': '${v}'`).join(", ")}}`;
const keys: string[] = ["cat", "dog", "emu", "fox", "gnu", "hen"];
let ring = build(["A", "B", "C"]);
console.log("ring:", `[${ring.map(([p, s]) => `(${p}, '${s}')`).join(", ")}]`);
const before: Record<string, string> = Object.fromEntries(keys.map(k => [k, owner(ring, k)]));
console.log("owners:", show(before));
ring = build(["A", "C"]);                     // server B leaves
const after: Record<string, string> = Object.fromEntries(keys.map(k => [k, owner(ring, k)]));
console.log("after B leaves:", show(after));
console.log("keys that moved:", `[${keys.filter(k => before[k] !== after[k]).map(k => `'${k}'`).join(", ")}]`, "(only B's keys)");
''')

t.code('minstack', py=r'''
class MinStack:
    def __init__(self):
        self.items = []                      # each entry: (value, smallest value at or below it)

    def push(self, x):
        low = min(x, self.items[-1][1]) if self.items else x
        self.items.append((x, low))

    def pop(self):
        return self.items.pop()[0]

    def get_min(self):
        return self.items[-1][1]             # no searching: the answer is stored with the top


s = MinStack()
for x in [5, 3, 7, 3, 2]:
    s.push(x)
    print(f"push {x}: min {s.get_min()}")
while len(s.items) > 1:
    x = s.pop()
    print(f"pop {x}: min {s.get_min()}")
''', js=r'''
class MinStack {
  constructor() { this.items = []; }          // each entry: [value, smallest value at or below it]
  push(x) {
    const low = this.items.length ? Math.min(x, this.items[this.items.length - 1][1]) : x;
    this.items.push([x, low]);
  }
  pop() { return this.items.pop()[0]; }
  getMin() { return this.items[this.items.length - 1][1]; }   // the answer is stored with the top
}

const s = new MinStack();
for (const x of [5, 3, 7, 3, 2]) { s.push(x); console.log(`push ${x}: min ${s.getMin()}`); }
while (s.items.length > 1) { const x = s.pop(); console.log(`pop ${x}: min ${s.getMin()}`); }
''', java=r'''
import java.util.*;

public class MinStackDemo {
    static class MinStack {
        ArrayDeque<int[]> items = new ArrayDeque<>();   // each entry: {value, smallest value at or below it}

        void push(int x) {
            int low = items.isEmpty() ? x : Math.min(x, items.peek()[1]);
            items.push(new int[]{x, low});
        }

        int pop() { return items.pop()[0]; }

        int getMin() { return items.peek()[1]; }     // the answer is stored with the top
    }

    public static void main(String[] args) {
        MinStack s = new MinStack();
        for (int x : new int[]{5, 3, 7, 3, 2}) { s.push(x); System.out.println("push " + x + ": min " + s.getMin()); }
        while (s.items.size() > 1) { int x = s.pop(); System.out.println("pop " + x + ": min " + s.getMin()); }
    }
}
''', ts=r'''
class MinStack {
  items: [number, number][];                  // each entry: [value, smallest value at or below it]
  constructor() { this.items = []; }
  push(x: number): void {
    const low = this.items.length ? Math.min(x, this.items[this.items.length - 1][1]) : x;
    this.items.push([x, low]);
  }
  pop(): number { return this.items.pop()![0]; }
  getMin(): number { return this.items[this.items.length - 1][1]; }   // the answer is stored with the top
}

const s = new MinStack();
for (const x of [5, 3, 7, 3, 2]) { s.push(x); console.log(`push ${x}: min ${s.getMin()}`); }
while (s.items.length > 1) { const x = s.pop(); console.log(`pop ${x}: min ${s.getMin()}`); }
''')

t.code('roundrobin', py=r'''
from collections import deque


class RoundRobin:
    def __init__(self, *lists):
        # a queue of (list, next position) for every list that still has items
        self.q = deque((lst, 0) for lst in lists if lst)

    def has_next(self):
        return bool(self.q)

    def next(self):
        lst, i = self.q.popleft()            # whose turn it is
        if i + 1 < len(lst):
            self.q.append((lst, i + 1))      # back of the line if it has more
        return lst[i]


it = RoundRobin([1, 2], [3, 4, 5, 6], [7])
out = []
while it.has_next():
    out.append(it.next())
print("round robin order:", out)
''', js=r'''
class RoundRobin {
  constructor(...lists) {
    // a queue of [list, next position] for every list that still has items
    this.q = lists.filter(l => l.length).map(l => [l, 0]);
    this.head = 0;
  }
  hasNext() { return this.head < this.q.length; }
  next() {
    const [lst, i] = this.q[this.head++];     // whose turn it is
    if (i + 1 < lst.length) this.q.push([lst, i + 1]);   // back of the line if it has more
    return lst[i];
  }
}

const it = new RoundRobin([1, 2], [3, 4, 5, 6], [7]);
const out = [];
while (it.hasNext()) out.push(it.next());
console.log("round robin order:", `[${out.join(", ")}]`);
''', java=r'''
import java.util.*;

public class RoundRobinIterator {
    static class RoundRobin {
        ArrayDeque<int[]> q = new ArrayDeque<>();    // {which list, next position}
        int[][] lists;

        RoundRobin(int[]... lists) {
            this.lists = lists;
            for (int k = 0; k < lists.length; k++) if (lists[k].length > 0) q.add(new int[]{k, 0});
        }

        boolean hasNext() { return !q.isEmpty(); }

        int next() {
            int[] turn = q.poll();                   // whose turn it is
            int[] lst = lists[turn[0]];
            if (turn[1] + 1 < lst.length) q.add(new int[]{turn[0], turn[1] + 1});   // back of the line
            return lst[turn[1]];
        }
    }

    public static void main(String[] args) {
        RoundRobin it = new RoundRobin(new int[]{1, 2}, new int[]{3, 4, 5, 6}, new int[]{7});
        List<Integer> out = new ArrayList<>();
        while (it.hasNext()) out.add(it.next());
        System.out.println("round robin order: " + out);
    }
}
''', ts=r'''
class RoundRobin {
  q: [number[], number][];
  head: number;
  constructor(...lists: number[][]) {
    // a queue of [list, next position] for every list that still has items
    this.q = lists.filter(l => l.length).map(l => [l, 0] as [number[], number]);
    this.head = 0;
  }
  hasNext(): boolean { return this.head < this.q.length; }
  next(): number {
    const [lst, i] = this.q[this.head++];     // whose turn it is
    if (i + 1 < lst.length) this.q.push([lst, i + 1]);   // back of the line if it has more
    return lst[i];
  }
}

const it = new RoundRobin([1, 2], [3, 4, 5, 6], [7]);
const out: number[] = [];
while (it.hasNext()) out.push(it.next());
console.log("round robin order:", `[${out.join(", ")}]`);
''')

t.code('ringbuffer', py=r'''
class RingBuffer:
    def __init__(self, size):
        self.data = [None] * size
        self.start = self.count = 0          # start: the oldest item, count: how many are stored

    def push(self, x):
        end = (self.start + self.count) % len(self.data)
        self.data[end] = x                   # write after the newest, wrapping round
        if self.count < len(self.data):
            self.count += 1
        else:
            self.start = (self.start + 1) % len(self.data)   # full: overwrite the oldest

    def items(self):
        return [self.data[(self.start + i) % len(self.data)] for i in range(self.count)]


temps = RingBuffer(4)
for x in [21, 23, 22, 26, 25, 24, 28]:
    temps.push(x)
    last = temps.items()
    print(f"read {x}: last {last}, average {sum(last) / len(last):.2f}")
''', js=r'''
class RingBuffer {
  constructor(size) { this.data = new Array(size).fill(null); this.start = 0; this.count = 0; }
  push(x) {
    const end = (this.start + this.count) % this.data.length;
    this.data[end] = x;                       // write after the newest, wrapping round
    if (this.count < this.data.length) this.count++;
    else this.start = (this.start + 1) % this.data.length;   // full: overwrite the oldest
  }
  items() { return Array.from({ length: this.count }, (_, i) => this.data[(this.start + i) % this.data.length]); }
}

const temps = new RingBuffer(4);
for (const x of [21, 23, 22, 26, 25, 24, 28]) {
  temps.push(x);
  const last = temps.items();
  console.log(`read ${x}: last [${last.join(", ")}], average ${(last.reduce((a, b) => a + b, 0) / last.length).toFixed(2)}`);
}
''', java=r'''
import java.util.*;

public class RingBufferDemo {
    static class RingBuffer {
        int[] data;
        int start = 0, count = 0;                    // start: the oldest item, count: how many are stored

        RingBuffer(int size) { data = new int[size]; }

        void push(int x) {
            int end = (start + count) % data.length;
            data[end] = x;                           // write after the newest, wrapping round
            if (count < data.length) count++;
            else start = (start + 1) % data.length;  // full: overwrite the oldest
        }

        List<Integer> items() {
            List<Integer> out = new ArrayList<>();
            for (int i = 0; i < count; i++) out.add(data[(start + i) % data.length]);
            return out;
        }
    }

    public static void main(String[] args) {
        RingBuffer temps = new RingBuffer(4);
        for (int x : new int[]{21, 23, 22, 26, 25, 24, 28}) {
            temps.push(x);
            List<Integer> last = temps.items();
            double avg = last.stream().mapToInt(Integer::intValue).average().orElse(0);
            System.out.println(String.format("read %d: last %s, average %.2f", x, last, avg));
        }
    }
}
''', ts=r'''
class RingBuffer {
  data: number[]; start: number; count: number;
  constructor(size: number) { this.data = new Array(size).fill(0); this.start = 0; this.count = 0; }
  push(x: number): void {
    const end = (this.start + this.count) % this.data.length;
    this.data[end] = x;                       // write after the newest, wrapping round
    if (this.count < this.data.length) this.count++;
    else this.start = (this.start + 1) % this.data.length;   // full: overwrite the oldest
  }
  items(): number[] { return Array.from({ length: this.count }, (_, i) => this.data[(this.start + i) % this.data.length]); }
}

const temps = new RingBuffer(4);
for (const x of [21, 23, 22, 26, 25, 24, 28]) {
  temps.push(x);
  const last = temps.items();
  console.log(`read ${x}: last [${last.join(", ")}], average ${(last.reduce((a, b) => a + b, 0) / last.length).toFixed(2)}`);
}
''')

# ---------------------------------------------------------------- practice programs
t.code('p_minstack', py=r'''
class MinStack:
    def __init__(self):
        self.items = []                      # each item is (value, smallest so far)

    def push(self, val):
        low = val if not self.items else min(val, self.items[-1][1])
        self.items.append((val, low))

    def pop(self):
        self.items.pop()

    def top(self):
        return self.items[-1][0]

    def get_min(self):
        return self.items[-1][1]


s = MinStack()
s.push(-2)
s.push(0)
s.push(-3)
print("getMin", s.get_min())
s.pop()
print("top", s.top())
print("getMin", s.get_min())
''', js=r'''
class MinStack {
  constructor() {
    this.items = [];                          // each item is [value, smallest so far]
  }
  push(val) {
    const low = this.items.length === 0 ? val : Math.min(val, this.items[this.items.length - 1][1]);
    this.items.push([val, low]);
  }
  pop() { this.items.pop(); }
  top() { return this.items[this.items.length - 1][0]; }
  getMin() { return this.items[this.items.length - 1][1]; }
}

const s = new MinStack();
s.push(-2);
s.push(0);
s.push(-3);
console.log("getMin", s.getMin());
s.pop();
console.log("top", s.top());
console.log("getMin", s.getMin());
''', java=r'''
import java.util.ArrayDeque;
import java.util.Deque;

public class MinStackDemo {
    static class MinStack {
        Deque<int[]> items = new ArrayDeque<>();     // each item is {value, smallest so far}

        void push(int val) {
            int low = items.isEmpty() ? val : Math.min(val, items.peek()[1]);
            items.push(new int[]{val, low});
        }
        void pop() { items.pop(); }
        int top() { return items.peek()[0]; }
        int getMin() { return items.peek()[1]; }
    }

    public static void main(String[] args) {
        MinStack s = new MinStack();
        s.push(-2);
        s.push(0);
        s.push(-3);
        System.out.println("getMin " + s.getMin());
        s.pop();
        System.out.println("top " + s.top());
        System.out.println("getMin " + s.getMin());
    }
}
''', ts=r'''
class MinStack {
  items: [number, number][];                  // each item is [value, smallest so far]
  constructor() {
    this.items = [];
  }
  push(val: number): void {
    const low = this.items.length === 0 ? val : Math.min(val, this.items[this.items.length - 1][1]);
    this.items.push([val, low]);
  }
  pop(): void { this.items.pop(); }
  top(): number { return this.items[this.items.length - 1][0]; }
  getMin(): number { return this.items[this.items.length - 1][1]; }
}

const s = new MinStack();
s.push(-2);
s.push(0);
s.push(-3);
console.log("getMin", s.getMin());
s.pop();
console.log("top", s.top());
console.log("getMin", s.getMin());
''')

t.code('p_recent', py=r'''
from collections import deque


class RecentCounter:
    def __init__(self):
        self.q = deque()

    def ping(self, t):
        self.q.append(t)
        while self.q[0] < t - 3000:          # drop pings older than 3000 ms
            self.q.popleft()
        return len(self.q)


rc = RecentCounter()
for t in [1, 100, 3001, 3002]:
    print("ping", t, "->", rc.ping(t))
''', js=r'''
class RecentCounter {
  constructor() {
    this.q = [];
    this.head = 0;                            // index of the oldest ping still kept
  }
  ping(t) {
    this.q.push(t);
    while (this.q[this.head] < t - 3000) this.head++;   // drop pings older than 3000 ms
    return this.q.length - this.head;
  }
}

const rc = new RecentCounter();
for (const t of [1, 100, 3001, 3002]) console.log("ping", t, "->", rc.ping(t));
''', java=r'''
import java.util.ArrayDeque;
import java.util.Deque;

public class RecentCounterDemo {
    static class RecentCounter {
        Deque<Integer> q = new ArrayDeque<>();

        int ping(int t) {
            q.addLast(t);
            while (q.peekFirst() < t - 3000) q.pollFirst();   // drop pings older than 3000 ms
            return q.size();
        }
    }

    public static void main(String[] args) {
        RecentCounter rc = new RecentCounter();
        for (int t : new int[]{1, 100, 3001, 3002}) System.out.println("ping " + t + " -> " + rc.ping(t));
    }
}
''', ts=r'''
class RecentCounter {
  q: number[];
  head: number;                               // index of the oldest ping still kept
  constructor() {
    this.q = [];
    this.head = 0;
  }
  ping(t: number): number {
    this.q.push(t);
    while (this.q[this.head] < t - 3000) this.head++;   // drop pings older than 3000 ms
    return this.q.length - this.head;
  }
}

const rc = new RecentCounter();
for (const t of [1, 100, 3001, 3002]) console.log("ping", t, "->", rc.ping(t));
''')

t.code('p_browser', py=r'''
class BrowserHistory:
    def __init__(self, homepage):
        self.pages = [homepage]
        self.cur = 0                          # page we are on
        self.end = 0                          # last page we may go forward to

    def visit(self, url):
        self.cur += 1
        if self.cur == len(self.pages):
            self.pages.append(url)
        else:
            self.pages[self.cur] = url
        self.end = self.cur                   # forward history is gone

    def back(self, steps):
        self.cur = max(0, self.cur - steps)
        return self.pages[self.cur]

    def forward(self, steps):
        self.cur = min(self.end, self.cur + steps)
        return self.pages[self.cur]


b = BrowserHistory("home.com")
b.visit("maps.com")
b.visit("news.com")
b.visit("video.com")
print("back 1:", b.back(1))
print("back 1:", b.back(1))
print("forward 1:", b.forward(1))
b.visit("shop.com")
print("forward 2:", b.forward(2))
print("back 2:", b.back(2))
print("back 7:", b.back(7))
''', js=r'''
class BrowserHistory {
  constructor(homepage) {
    this.pages = [homepage];
    this.cur = 0;                             // page we are on
    this.end = 0;                             // last page we may go forward to
  }
  visit(url) {
    this.cur++;
    this.pages[this.cur] = url;
    this.end = this.cur;                      // forward history is gone
  }
  back(steps) {
    this.cur = Math.max(0, this.cur - steps);
    return this.pages[this.cur];
  }
  forward(steps) {
    this.cur = Math.min(this.end, this.cur + steps);
    return this.pages[this.cur];
  }
}

const b = new BrowserHistory("home.com");
b.visit("maps.com");
b.visit("news.com");
b.visit("video.com");
console.log("back 1:", b.back(1));
console.log("back 1:", b.back(1));
console.log("forward 1:", b.forward(1));
b.visit("shop.com");
console.log("forward 2:", b.forward(2));
console.log("back 2:", b.back(2));
console.log("back 7:", b.back(7));
''', java=r'''
import java.util.ArrayList;
import java.util.List;

public class BrowserHistoryDemo {
    static class BrowserHistory {
        List<String> pages = new ArrayList<>();
        int cur = 0;                                 // page we are on
        int end = 0;                                 // last page we may go forward to

        BrowserHistory(String homepage) { pages.add(homepage); }

        void visit(String url) {
            cur++;
            if (cur == pages.size()) pages.add(url);
            else pages.set(cur, url);
            end = cur;                               // forward history is gone
        }
        String back(int steps) {
            cur = Math.max(0, cur - steps);
            return pages.get(cur);
        }
        String forward(int steps) {
            cur = Math.min(end, cur + steps);
            return pages.get(cur);
        }
    }

    public static void main(String[] args) {
        BrowserHistory b = new BrowserHistory("home.com");
        b.visit("maps.com");
        b.visit("news.com");
        b.visit("video.com");
        System.out.println("back 1: " + b.back(1));
        System.out.println("back 1: " + b.back(1));
        System.out.println("forward 1: " + b.forward(1));
        b.visit("shop.com");
        System.out.println("forward 2: " + b.forward(2));
        System.out.println("back 2: " + b.back(2));
        System.out.println("back 7: " + b.back(7));
    }
}
''', ts=r'''
class BrowserHistory {
  pages: string[];
  cur: number;                                // page we are on
  end: number;                                // last page we may go forward to
  constructor(homepage: string) {
    this.pages = [homepage];
    this.cur = 0;
    this.end = 0;
  }
  visit(url: string): void {
    this.cur++;
    this.pages[this.cur] = url;
    this.end = this.cur;                      // forward history is gone
  }
  back(steps: number): string {
    this.cur = Math.max(0, this.cur - steps);
    return this.pages[this.cur];
  }
  forward(steps: number): string {
    this.cur = Math.min(this.end, this.cur + steps);
    return this.pages[this.cur];
  }
}

const b = new BrowserHistory("home.com");
b.visit("maps.com");
b.visit("news.com");
b.visit("video.com");
console.log("back 1:", b.back(1));
console.log("back 1:", b.back(1));
console.log("forward 1:", b.forward(1));
b.visit("shop.com");
console.log("forward 2:", b.forward(2));
console.log("back 2:", b.back(2));
console.log("back 7:", b.back(7));
''')

t.code('p_peek', py=r'''
class ListIter:
    def __init__(self, nums):
        self.nums = nums
        self.i = 0

    def has_next(self):
        return self.i < len(self.nums)

    def next(self):
        self.i += 1
        return self.nums[self.i - 1]


class PeekingIterator:
    def __init__(self, it):
        self.it = it
        self.ahead = it.next() if it.has_next() else None   # one value read early

    def peek(self):
        return self.ahead

    def next(self):
        val = self.ahead
        self.ahead = self.it.next() if self.it.has_next() else None
        return val

    def has_next(self):
        return self.ahead is not None


p = PeekingIterator(ListIter([1, 2, 3]))
print("next", p.next())
print("peek", p.peek())
print("next", p.next())
print("next", p.next())
print("hasNext", str(p.has_next()).lower())
''', js=r'''
class ListIter {
  constructor(nums) {
    this.nums = nums;
    this.i = 0;
  }
  hasNext() { return this.i < this.nums.length; }
  next() { return this.nums[this.i++]; }
}

class PeekingIterator {
  constructor(it) {
    this.it = it;
    this.ahead = it.hasNext() ? it.next() : null;   // one value read early
  }
  peek() { return this.ahead; }
  next() {
    const val = this.ahead;
    this.ahead = this.it.hasNext() ? this.it.next() : null;
    return val;
  }
  hasNext() { return this.ahead !== null; }
}

const p = new PeekingIterator(new ListIter([1, 2, 3]));
console.log("next", p.next());
console.log("peek", p.peek());
console.log("next", p.next());
console.log("next", p.next());
console.log("hasNext", p.hasNext());
''', java=r'''
public class PeekingDemo {
    static class ListIter {
        int[] nums;
        int i = 0;
        ListIter(int[] nums) { this.nums = nums; }
        boolean hasNext() { return i < nums.length; }
        int next() { return nums[i++]; }
    }

    static class PeekingIterator {
        ListIter it;
        Integer ahead;                               // one value read early

        PeekingIterator(ListIter it) {
            this.it = it;
            ahead = it.hasNext() ? it.next() : null;
        }
        Integer peek() { return ahead; }
        Integer next() {
            Integer val = ahead;
            ahead = it.hasNext() ? it.next() : null;
            return val;
        }
        boolean hasNext() { return ahead != null; }
    }

    public static void main(String[] args) {
        PeekingIterator p = new PeekingIterator(new ListIter(new int[]{1, 2, 3}));
        System.out.println("next " + p.next());
        System.out.println("peek " + p.peek());
        System.out.println("next " + p.next());
        System.out.println("next " + p.next());
        System.out.println("hasNext " + p.hasNext());
    }
}
''', ts=r'''
class ListIter {
  nums: number[];
  i: number;
  constructor(nums: number[]) {
    this.nums = nums;
    this.i = 0;
  }
  hasNext(): boolean { return this.i < this.nums.length; }
  next(): number { return this.nums[this.i++]; }
}

class PeekingIterator {
  it: ListIter;
  ahead: number | null;                       // one value read early
  constructor(it: ListIter) {
    this.it = it;
    this.ahead = it.hasNext() ? it.next() : null;
  }
  peek(): number | null { return this.ahead; }
  next(): number | null {
    const val = this.ahead;
    this.ahead = this.it.hasNext() ? this.it.next() : null;
    return val;
  }
  hasNext(): boolean { return this.ahead !== null; }
}

const p = new PeekingIterator(new ListIter([1, 2, 3]));
console.log("next", p.next());
console.log("peek", p.peek());
console.log("next", p.next());
console.log("next", p.next());
console.log("hasNext", p.hasNext());
''')

t.code('p_deque', py=r'''
class MyCircularDeque:
    def __init__(self, k):
        self.buf = [0] * k
        self.front = 0                        # index of the first item
        self.size = 0

    def insert_front(self, v):
        if self.size == len(self.buf):
            return False
        self.front = (self.front - 1) % len(self.buf)   # step back with wrap around
        self.buf[self.front] = v
        self.size += 1
        return True

    def insert_last(self, v):
        if self.size == len(self.buf):
            return False
        self.buf[(self.front + self.size) % len(self.buf)] = v
        self.size += 1
        return True

    def delete_last(self):
        if self.size == 0:
            return False
        self.size -= 1
        return True

    def get_front(self):
        return -1 if self.size == 0 else self.buf[self.front]

    def get_rear(self):
        return -1 if self.size == 0 else self.buf[(self.front + self.size - 1) % len(self.buf)]

    def is_full(self):
        return self.size == len(self.buf)


def show(x):
    return str(x).lower()


d = MyCircularDeque(3)
print("insertLast 1", show(d.insert_last(1)))
print("insertLast 2", show(d.insert_last(2)))
print("insertFront 3", show(d.insert_front(3)))
print("insertFront 4", show(d.insert_front(4)))
print("getRear", d.get_rear())
print("isFull", show(d.is_full()))
print("deleteLast", show(d.delete_last()))
print("insertFront 4", show(d.insert_front(4)))
print("getFront", d.get_front())
''', js=r'''
class MyCircularDeque {
  constructor(k) {
    this.buf = new Array(k).fill(0);
    this.front = 0;                           // index of the first item
    this.size = 0;
  }
  insertFront(v) {
    if (this.size === this.buf.length) return false;
    this.front = (this.front - 1 + this.buf.length) % this.buf.length;   // step back with wrap around
    this.buf[this.front] = v;
    this.size++;
    return true;
  }
  insertLast(v) {
    if (this.size === this.buf.length) return false;
    this.buf[(this.front + this.size) % this.buf.length] = v;
    this.size++;
    return true;
  }
  deleteLast() {
    if (this.size === 0) return false;
    this.size--;
    return true;
  }
  getFront() { return this.size === 0 ? -1 : this.buf[this.front]; }
  getRear() { return this.size === 0 ? -1 : this.buf[(this.front + this.size - 1) % this.buf.length]; }
  isFull() { return this.size === this.buf.length; }
}

const d = new MyCircularDeque(3);
console.log("insertLast 1", d.insertLast(1));
console.log("insertLast 2", d.insertLast(2));
console.log("insertFront 3", d.insertFront(3));
console.log("insertFront 4", d.insertFront(4));
console.log("getRear", d.getRear());
console.log("isFull", d.isFull());
console.log("deleteLast", d.deleteLast());
console.log("insertFront 4", d.insertFront(4));
console.log("getFront", d.getFront());
''', java=r'''
public class CircularDequeDemo {
    static class MyCircularDeque {
        int[] buf;
        int front = 0;                               // index of the first item
        int size = 0;

        MyCircularDeque(int k) { buf = new int[k]; }

        boolean insertFront(int v) {
            if (size == buf.length) return false;
            front = (front - 1 + buf.length) % buf.length;   // step back with wrap around
            buf[front] = v;
            size++;
            return true;
        }
        boolean insertLast(int v) {
            if (size == buf.length) return false;
            buf[(front + size) % buf.length] = v;
            size++;
            return true;
        }
        boolean deleteLast() {
            if (size == 0) return false;
            size--;
            return true;
        }
        int getFront() { return size == 0 ? -1 : buf[front]; }
        int getRear() { return size == 0 ? -1 : buf[(front + size - 1) % buf.length]; }
        boolean isFull() { return size == buf.length; }
    }

    public static void main(String[] args) {
        MyCircularDeque d = new MyCircularDeque(3);
        System.out.println("insertLast 1 " + d.insertLast(1));
        System.out.println("insertLast 2 " + d.insertLast(2));
        System.out.println("insertFront 3 " + d.insertFront(3));
        System.out.println("insertFront 4 " + d.insertFront(4));
        System.out.println("getRear " + d.getRear());
        System.out.println("isFull " + d.isFull());
        System.out.println("deleteLast " + d.deleteLast());
        System.out.println("insertFront 4 " + d.insertFront(4));
        System.out.println("getFront " + d.getFront());
    }
}
''', ts=r'''
class MyCircularDeque {
  buf: number[];
  front: number;                              // index of the first item
  size: number;
  constructor(k: number) {
    this.buf = new Array(k).fill(0);
    this.front = 0;
    this.size = 0;
  }
  insertFront(v: number): boolean {
    if (this.size === this.buf.length) return false;
    this.front = (this.front - 1 + this.buf.length) % this.buf.length;   // step back with wrap around
    this.buf[this.front] = v;
    this.size++;
    return true;
  }
  insertLast(v: number): boolean {
    if (this.size === this.buf.length) return false;
    this.buf[(this.front + this.size) % this.buf.length] = v;
    this.size++;
    return true;
  }
  deleteLast(): boolean {
    if (this.size === 0) return false;
    this.size--;
    return true;
  }
  getFront(): number { return this.size === 0 ? -1 : this.buf[this.front]; }
  getRear(): number { return this.size === 0 ? -1 : this.buf[(this.front + this.size - 1) % this.buf.length]; }
  isFull(): boolean { return this.size === this.buf.length; }
}

const d = new MyCircularDeque(3);
console.log("insertLast 1", d.insertLast(1));
console.log("insertLast 2", d.insertLast(2));
console.log("insertFront 3", d.insertFront(3));
console.log("insertFront 4", d.insertFront(4));
console.log("getRear", d.getRear());
console.log("isFull", d.isFull());
console.log("deleteLast", d.deleteLast());
console.log("insertFront 4", d.insertFront(4));
console.log("getFront", d.getFront());
''')

t.code('p_nested', py=r'''
class NestedIterator:
    def __init__(self, nested):
        self.stack = [[nested, 0]]           # each entry: a list and our place in it

    def _settle(self):
        # walk down until the top of the stack points at a plain number
        while self.stack:
            lst, i = self.stack[-1]
            if i == len(lst):
                self.stack.pop()
            elif isinstance(lst[i], list):
                self.stack[-1][1] += 1
                self.stack.append([lst[i], 0])
            else:
                return True
        return False

    def has_next(self):
        return self._settle()

    def next(self):
        self._settle()
        lst, i = self.stack[-1]
        self.stack[-1][1] += 1
        return lst[i]


for nested in [[[1, 1], 2, [1, 1]], [1, [4, [6]]], [[], [3]]]:
    it = NestedIterator(nested)
    out = []
    while it.has_next():
        out.append(it.next())
    print(out)
''', js=r'''
class NestedIterator {
  constructor(nested) {
    this.stack = [[nested, 0]];               // each entry: a list and our place in it
  }
  settle() {
    // walk down until the top of the stack points at a plain number
    while (this.stack.length > 0) {
      const top = this.stack[this.stack.length - 1];
      const [lst, i] = top;
      if (i === lst.length) this.stack.pop();
      else if (Array.isArray(lst[i])) {
        top[1]++;
        this.stack.push([lst[i], 0]);
      } else return true;
    }
    return false;
  }
  hasNext() { return this.settle(); }
  next() {
    this.settle();
    const top = this.stack[this.stack.length - 1];
    return top[0][top[1]++];
  }
}

for (const nested of [[[1, 1], 2, [1, 1]], [1, [4, [6]]], [[], [3]]]) {
  const it = new NestedIterator(nested);
  const out = [];
  while (it.hasNext()) out.push(it.next());
  console.log("[" + out.join(", ") + "]");
}
''', java=r'''
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;

public class NestedIteratorDemo {
    static class NestedIterator {
        Deque<Object[]> lists = new ArrayDeque<>();  // the lists we are inside
        Deque<Integer> places = new ArrayDeque<>();  // our place in each one

        NestedIterator(Object[] nested) {
            lists.push(nested);
            places.push(0);
        }

        boolean settle() {
            // walk down until the top of the stack points at a plain number
            while (!lists.isEmpty()) {
                Object[] lst = lists.peek();
                int i = places.peek();
                if (i == lst.length) {
                    lists.pop();
                    places.pop();
                } else if (lst[i] instanceof Object[]) {
                    places.push(places.pop() + 1);
                    lists.push((Object[]) lst[i]);
                    places.push(0);
                } else return true;
            }
            return false;
        }
        boolean hasNext() { return settle(); }
        int next() {
            settle();
            int i = places.pop();
            places.push(i + 1);
            return (Integer) lists.peek()[i];
        }
    }

    public static void main(String[] args) {
        Object[][] tests = {
            {new Object[]{1, 1}, 2, new Object[]{1, 1}},
            {1, new Object[]{4, new Object[]{6}}},
            {new Object[]{}, new Object[]{3}},
        };
        for (Object[] nested : tests) {
            NestedIterator it = new NestedIterator(nested);
            List<Integer> out = new ArrayList<>();
            while (it.hasNext()) out.add(it.next());
            System.out.println(out);
        }
    }
}
''', ts=r'''
type Nested = number | Nested[];

class NestedIterator {
  stack: [Nested[], number][];                // each entry: a list and our place in it
  constructor(nested: Nested[]) {
    this.stack = [[nested, 0]];
  }
  settle(): boolean {
    // walk down until the top of the stack points at a plain number
    while (this.stack.length > 0) {
      const top = this.stack[this.stack.length - 1];
      const lst = top[0];
      const item = lst[top[1]];
      if (top[1] === lst.length) this.stack.pop();
      else if (Array.isArray(item)) {
        top[1]++;
        this.stack.push([item, 0]);
      } else return true;
    }
    return false;
  }
  hasNext(): boolean { return this.settle(); }
  next(): number {
    this.settle();
    const top = this.stack[this.stack.length - 1];
    return top[0][top[1]++] as number;
  }
}

const tests: Nested[][] = [[[1, 1], 2, [1, 1]], [1, [4, [6]]], [[], [3]]];
for (const nested of tests) {
  const it = new NestedIterator(nested);
  const out: number[] = [];
  while (it.hasNext()) out.push(it.next());
  console.log("[" + out.join(", ") + "]");
}
''')

t.code('p_twitter', py=r'''
class Twitter:
    def __init__(self):
        self.clock = 0
        self.tweets = {}                      # user -> list of (time, tweet id)
        self.follows = {}                     # user -> set of people they follow

    def post_tweet(self, user, tweet):
        self.clock += 1
        self.tweets.setdefault(user, []).append((self.clock, tweet))

    def get_news_feed(self, user):
        people = {user} | self.follows.get(user, set())
        pool = []
        for p in people:
            pool += self.tweets.get(p, [])[-10:]   # only the newest 10 of each person can matter
        pool.sort(reverse=True)               # newest time first
        return [tweet for _, tweet in pool[:10]]

    def follow(self, a, b):
        if a != b:
            self.follows.setdefault(a, set()).add(b)

    def unfollow(self, a, b):
        self.follows.get(a, set()).discard(b)


tw = Twitter()
tw.post_tweet(1, 5)
print("feed of 1:", tw.get_news_feed(1))
tw.follow(1, 2)
tw.post_tweet(2, 6)
print("feed of 1:", tw.get_news_feed(1))
tw.unfollow(1, 2)
print("feed of 1:", tw.get_news_feed(1))
''', js=r'''
class Twitter {
  constructor() {
    this.clock = 0;
    this.tweets = new Map();                  // user -> list of [time, tweet id]
    this.follows = new Map();                 // user -> set of people they follow
  }
  postTweet(user, tweet) {
    this.clock++;
    if (!this.tweets.has(user)) this.tweets.set(user, []);
    this.tweets.get(user).push([this.clock, tweet]);
  }
  getNewsFeed(user) {
    const people = new Set([user, ...(this.follows.get(user) || [])]);
    const pool = [];
    for (const p of people) pool.push(...(this.tweets.get(p) || []).slice(-10));   // newest 10 each
    pool.sort((x, y) => y[0] - x[0]);         // newest time first
    return pool.slice(0, 10).map(x => x[1]);
  }
  follow(a, b) {
    if (a === b) return;
    if (!this.follows.has(a)) this.follows.set(a, new Set());
    this.follows.get(a).add(b);
  }
  unfollow(a, b) {
    if (this.follows.has(a)) this.follows.get(a).delete(b);
  }
}

const show = xs => "[" + xs.join(", ") + "]";
const tw = new Twitter();
tw.postTweet(1, 5);
console.log("feed of 1:", show(tw.getNewsFeed(1)));
tw.follow(1, 2);
tw.postTweet(2, 6);
console.log("feed of 1:", show(tw.getNewsFeed(1)));
tw.unfollow(1, 2);
console.log("feed of 1:", show(tw.getNewsFeed(1)));
''', java=r'''
import java.util.*;

public class TwitterDemo {
    static class Twitter {
        int clock = 0;
        Map<Integer, List<int[]>> tweets = new HashMap<>();   // user -> list of {time, tweet id}
        Map<Integer, Set<Integer>> follows = new HashMap<>(); // user -> people they follow

        void postTweet(int user, int tweet) {
            clock++;
            tweets.computeIfAbsent(user, k -> new ArrayList<>()).add(new int[]{clock, tweet});
        }
        List<Integer> getNewsFeed(int user) {
            Set<Integer> people = new HashSet<>(follows.getOrDefault(user, Set.of()));
            people.add(user);
            // a max heap on time, like merging sorted lists
            PriorityQueue<int[]> heap = new PriorityQueue<>((x, y) -> y[0] - x[0]);
            for (int p : people) {
                List<int[]> mine = tweets.getOrDefault(p, List.of());
                heap.addAll(mine.subList(Math.max(0, mine.size() - 10), mine.size()));
            }
            List<Integer> feed = new ArrayList<>();
            while (!heap.isEmpty() && feed.size() < 10) feed.add(heap.poll()[1]);
            return feed;
        }
        void follow(int a, int b) {
            if (a != b) follows.computeIfAbsent(a, k -> new HashSet<>()).add(b);
        }
        void unfollow(int a, int b) {
            if (follows.containsKey(a)) follows.get(a).remove(b);
        }
    }

    public static void main(String[] args) {
        Twitter tw = new Twitter();
        tw.postTweet(1, 5);
        System.out.println("feed of 1: " + tw.getNewsFeed(1));
        tw.follow(1, 2);
        tw.postTweet(2, 6);
        System.out.println("feed of 1: " + tw.getNewsFeed(1));
        tw.unfollow(1, 2);
        System.out.println("feed of 1: " + tw.getNewsFeed(1));
    }
}
''', ts=r'''
class Twitter {
  clock: number;
  tweets: Map<number, [number, number][]>;   // user -> list of [time, tweet id]
  follows: Map<number, Set<number>>;         // user -> set of people they follow
  constructor() {
    this.clock = 0;
    this.tweets = new Map();
    this.follows = new Map();
  }
  postTweet(user: number, tweet: number): void {
    this.clock++;
    if (!this.tweets.has(user)) this.tweets.set(user, []);
    this.tweets.get(user)?.push([this.clock, tweet]);
  }
  getNewsFeed(user: number): number[] {
    const people = new Set<number>([user, ...(this.follows.get(user) || [])]);
    const pool: [number, number][] = [];
    for (const p of people) pool.push(...(this.tweets.get(p) || []).slice(-10));   // newest 10 each
    pool.sort((x, y) => y[0] - x[0]);         // newest time first
    return pool.slice(0, 10).map(x => x[1]);
  }
  follow(a: number, b: number): void {
    if (a === b) return;
    if (!this.follows.has(a)) this.follows.set(a, new Set());
    this.follows.get(a)?.add(b);
  }
  unfollow(a: number, b: number): void {
    this.follows.get(a)?.delete(b);
  }
}

const show = (xs: number[]): string => "[" + xs.join(", ") + "]";
const tw = new Twitter();
tw.postTweet(1, 5);
console.log("feed of 1:", show(tw.getNewsFeed(1)));
tw.follow(1, 2);
tw.postTweet(2, 6);
console.log("feed of 1:", show(tw.getNewsFeed(1)));
tw.unfollow(1, 2);
console.log("feed of 1:", show(tw.getNewsFeed(1)));
''')

t.code('p_allone', py=r'''
class Bucket:
    def __init__(self, count):
        self.count = count
        self.keys = {}                        # keys with this count (a dict keeps order)
        self.prev = None
        self.next = None


class AllOne:
    def __init__(self):
        self.head = Bucket(0)                 # sentinel before the smallest count
        self.tail = Bucket(0)                 # sentinel after the largest count
        self.head.next, self.tail.prev = self.tail, self.head
        self.where = {}                       # key -> its bucket

    def _add_after(self, b, count):
        nb = Bucket(count)
        nb.prev, nb.next = b, b.next
        b.next.prev = nb
        b.next = nb
        return nb

    def _drop(self, b, key):
        del b.keys[key]
        if not b.keys:                        # empty buckets leave the list
            b.prev.next, b.next.prev = b.next, b.prev

    def inc(self, key):
        b = self.where.get(key, self.head)
        nb = b.next
        if nb is self.tail or nb.count != b.count + 1:
            nb = self._add_after(b, b.count + 1)
        nb.keys[key] = True
        self.where[key] = nb
        if b is not self.head:
            self._drop(b, key)

    def dec(self, key):
        b = self.where[key]
        if b.count == 1:
            del self.where[key]
        else:
            pb = b.prev
            if pb is self.head or pb.count != b.count - 1:
                pb = self._add_after(b.prev, b.count - 1)
            pb.keys[key] = True
            self.where[key] = pb
        self._drop(b, key)

    def get_max_key(self):
        return "" if self.tail.prev is self.head else next(iter(self.tail.prev.keys))

    def get_min_key(self):
        return "" if self.head.next is self.tail else next(iter(self.head.next.keys))


a = AllOne()
a.inc("hello")
a.inc("hello")
print("max", a.get_max_key(), " min", a.get_min_key())
a.inc("leet")
print("max", a.get_max_key(), " min", a.get_min_key())
a.dec("hello")
a.dec("hello")
print("max", a.get_max_key(), " min", a.get_min_key())
''', js=r'''
class Bucket {
  constructor(count) {
    this.count = count;
    this.keys = new Set();                    // keys with this count (a Set keeps order)
    this.prev = null;
    this.next = null;
  }
}

class AllOne {
  constructor() {
    this.head = new Bucket(0);                // sentinel before the smallest count
    this.tail = new Bucket(0);                // sentinel after the largest count
    this.head.next = this.tail;
    this.tail.prev = this.head;
    this.where = new Map();                   // key -> its bucket
  }
  addAfter(b, count) {
    const nb = new Bucket(count);
    nb.prev = b;
    nb.next = b.next;
    b.next.prev = nb;
    b.next = nb;
    return nb;
  }
  drop(b, key) {
    b.keys.delete(key);
    if (b.keys.size === 0) {                  // empty buckets leave the list
      b.prev.next = b.next;
      b.next.prev = b.prev;
    }
  }
  inc(key) {
    const b = this.where.get(key) || this.head;
    let nb = b.next;
    if (nb === this.tail || nb.count !== b.count + 1) nb = this.addAfter(b, b.count + 1);
    nb.keys.add(key);
    this.where.set(key, nb);
    if (b !== this.head) this.drop(b, key);
  }
  dec(key) {
    const b = this.where.get(key);
    if (b.count === 1) this.where.delete(key);
    else {
      let pb = b.prev;
      if (pb === this.head || pb.count !== b.count - 1) pb = this.addAfter(b.prev, b.count - 1);
      pb.keys.add(key);
      this.where.set(key, pb);
    }
    this.drop(b, key);
  }
  getMaxKey() { return this.tail.prev === this.head ? "" : this.tail.prev.keys.values().next().value; }
  getMinKey() { return this.head.next === this.tail ? "" : this.head.next.keys.values().next().value; }
}

const a = new AllOne();
a.inc("hello");
a.inc("hello");
console.log("max", a.getMaxKey(), " min", a.getMinKey());
a.inc("leet");
console.log("max", a.getMaxKey(), " min", a.getMinKey());
a.dec("hello");
a.dec("hello");
console.log("max", a.getMaxKey(), " min", a.getMinKey());
''', java=r'''
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.Map;

public class AllOneDemo {
    static class Bucket {
        int count;
        LinkedHashSet<String> keys = new LinkedHashSet<>();   // keys with this count, in order
        Bucket prev, next;
        Bucket(int count) { this.count = count; }
    }

    static class AllOne {
        Bucket head = new Bucket(0);                 // sentinel before the smallest count
        Bucket tail = new Bucket(0);                 // sentinel after the largest count
        Map<String, Bucket> where = new HashMap<>(); // key -> its bucket

        AllOne() {
            head.next = tail;
            tail.prev = head;
        }
        Bucket addAfter(Bucket b, int count) {
            Bucket nb = new Bucket(count);
            nb.prev = b;
            nb.next = b.next;
            b.next.prev = nb;
            b.next = nb;
            return nb;
        }
        void drop(Bucket b, String key) {
            b.keys.remove(key);
            if (b.keys.isEmpty()) {                  // empty buckets leave the list
                b.prev.next = b.next;
                b.next.prev = b.prev;
            }
        }
        void inc(String key) {
            Bucket b = where.getOrDefault(key, head);
            Bucket nb = b.next;
            if (nb == tail || nb.count != b.count + 1) nb = addAfter(b, b.count + 1);
            nb.keys.add(key);
            where.put(key, nb);
            if (b != head) drop(b, key);
        }
        void dec(String key) {
            Bucket b = where.get(key);
            if (b.count == 1) where.remove(key);
            else {
                Bucket pb = b.prev;
                if (pb == head || pb.count != b.count - 1) pb = addAfter(b.prev, b.count - 1);
                pb.keys.add(key);
                where.put(key, pb);
            }
            drop(b, key);
        }
        String getMaxKey() { return tail.prev == head ? "" : tail.prev.keys.iterator().next(); }
        String getMinKey() { return head.next == tail ? "" : head.next.keys.iterator().next(); }
    }

    public static void main(String[] args) {
        AllOne a = new AllOne();
        a.inc("hello");
        a.inc("hello");
        System.out.println("max " + a.getMaxKey() + "  min " + a.getMinKey());
        a.inc("leet");
        System.out.println("max " + a.getMaxKey() + "  min " + a.getMinKey());
        a.dec("hello");
        a.dec("hello");
        System.out.println("max " + a.getMaxKey() + "  min " + a.getMinKey());
    }
}
''', ts=r'''
class Bucket {
  count: number;
  keys: Set<string>;                          // keys with this count (a Set keeps order)
  prev: Bucket | null;
  next: Bucket | null;
  constructor(count: number) {
    this.count = count;
    this.keys = new Set();
    this.prev = null;
    this.next = null;
  }
}

class AllOne {
  head: Bucket;                               // sentinel before the smallest count
  tail: Bucket;                               // sentinel after the largest count
  where: Map<string, Bucket>;                 // key -> its bucket
  constructor() {
    this.head = new Bucket(0);
    this.tail = new Bucket(0);
    this.head.next = this.tail;
    this.tail.prev = this.head;
    this.where = new Map();
  }
  addAfter(b: Bucket, count: number): Bucket {
    const nb = new Bucket(count);
    const after = b.next as Bucket;
    nb.prev = b;
    nb.next = after;
    after.prev = nb;
    b.next = nb;
    return nb;
  }
  drop(b: Bucket, key: string): void {
    b.keys.delete(key);
    if (b.keys.size === 0) {                  // empty buckets leave the list
      (b.prev as Bucket).next = b.next;
      (b.next as Bucket).prev = b.prev;
    }
  }
  inc(key: string): void {
    const b = this.where.get(key) || this.head;
    let nb = b.next as Bucket;
    if (nb === this.tail || nb.count !== b.count + 1) nb = this.addAfter(b, b.count + 1);
    nb.keys.add(key);
    this.where.set(key, nb);
    if (b !== this.head) this.drop(b, key);
  }
  dec(key: string): void {
    const b = this.where.get(key) as Bucket;
    if (b.count === 1) this.where.delete(key);
    else {
      let pb = b.prev as Bucket;
      if (pb === this.head || pb.count !== b.count - 1) pb = this.addAfter(pb, b.count - 1);
      pb.keys.add(key);
      this.where.set(key, pb);
    }
    this.drop(b, key);
  }
  getMaxKey(): string {
    const b = this.tail.prev as Bucket;
    return b === this.head ? "" : (b.keys.values().next().value as string);
  }
  getMinKey(): string {
    const b = this.head.next as Bucket;
    return b === this.tail ? "" : (b.keys.values().next().value as string);
  }
}

const a = new AllOne();
a.inc("hello");
a.inc("hello");
console.log("max", a.getMaxKey(), " min", a.getMinKey());
a.inc("leet");
console.log("max", a.getMaxKey(), " min", a.getMinKey());
a.dec("hello");
a.dec("hello");
console.log("max", a.getMaxKey(), " min", a.getMinKey());
''')
t.leet(155, 'e', 'p_minstack', title='Min Stack', url='https://leetcode.com/problems/min-stack/', diff='Medium',
       statement='<p>Design a stack that supports push, pop, top and getMin, where getMin returns the smallest item in the stack. Every operation must run in O(1) time.</p>',
       example='push(-2), push(0), push(-3)\ngetMin()  →  -3\npop()\ntop()  →  0\ngetMin()  →  -2',
       hint='Store the smallest value so far next to every item.',
       approach='<p>Each stack entry is a pair: the value and the minimum of everything at or below it. A push compares the new value with the minimum of the entry below. A pop removes the pair, so the minimum below comes back by itself.</p>',
       time='O(1) per operation', space='O(n)')
t.leet(933, 'e', 'p_recent', title='Number of Recent Calls', url='https://leetcode.com/problems/number-of-recent-calls/', diff='Easy',
       statement='<p>Each call to ping(t) adds a request at time t milliseconds and returns how many requests happened in the range [t − 3000, t]. Every t is larger than the one before.</p>',
       example='ping(1)  →  1\nping(100)  →  2\nping(3001)  →  3\nping(3002)  →  3',
       hint='Old requests never come back into the window.',
       approach='<p>Keep the times in a queue. Add the new time at the back, then remove times older than t − 3000 from the front. The queue length is the answer. Each time is added and removed once.</p>',
       time='O(1) amortised per ping', space='O(w) for w requests in the window')
t.leet(1472, 'm', 'p_browser', title='Design Browser History', url='https://leetcode.com/problems/design-browser-history/', diff='Medium',
       statement='<p>A browser starts on a homepage. visit(url) opens a page and clears the forward history. back(steps) and forward(steps) move at most that many pages and return the page you land on.</p>',
       example='visit maps, news, video\nback(1)  →  news\nback(1)  →  maps\nforward(1)  →  news\nvisit shop\nforward(2)  →  shop\nback(2)  →  maps\nback(7)  →  home',
       hint='One list, a pointer for the current page, and a pointer for the last page you may go forward to.',
       approach='<p>Store pages in an array. cur is where you are and end is the furthest forward page. visit writes at cur + 1 and sets end to it, which forgets the old forward pages without deleting them. back and forward just move cur, clamped between 0 and end.</p>',
       time='O(1) per operation', space='O(n)')
t.leet(284, 'm', 'p_peek', title='Peeking Iterator', url='https://leetcode.com/problems/peeking-iterator/', diff='Medium',
       statement='<p>Wrap an iterator that has next and hasNext so it also supports peek, which returns the next item without moving forward.</p>',
       example='[1, 2, 3]\nnext()  →  1\npeek()  →  2\nnext()  →  2\nnext()  →  3\nhasNext()  →  false',
       hint='Read one item early and keep it in your pocket.',
       approach='<p>Store the next value ahead of time. peek returns it, next returns it and reads the following one, and hasNext checks whether a value is stored. This is the same idea as a one token look ahead in a parser.</p>',
       time='O(1) per operation', space='O(1)')
t.leet(641, 'h', 'p_deque', title='Design Circular Deque', url='https://leetcode.com/problems/design-circular-deque/', diff='Medium',
       statement='<p>Design a double ended queue of fixed size k that supports insertFront, insertLast, deleteFront, deleteLast, getFront, getRear, isEmpty and isFull.</p>',
       example='k = 3\ninsertLast(1) → true, insertLast(2) → true\ninsertFront(3) → true, insertFront(4) → false\ngetRear() → 2, isFull() → true\ndeleteLast() → true, insertFront(4) → true\ngetFront() → 4',
       hint='A ring buffer with a front index and a size.',
       approach='<p>Use an array of size k. The front index moves back one step, with wrap around, when you insert at the front. The rear is at (front + size − 1) mod k. Checking size against k tells you whether it is empty or full.</p>',
       time='O(1) per operation', space='O(k)')
t.leet(341, 'h', 'p_nested', title='Flatten Nested List Iterator', url='https://leetcode.com/problems/flatten-nested-list-iterator/', diff='Medium',
       statement='<p>Given a nested list where each item is a number or another list, build an iterator that returns all numbers in order, one at a time.</p>',
       example='[[1,1],2,[1,1]]  →  1, 1, 2, 1, 1\n[1,[4,[6]]]  →  1, 4, 6',
       hint='Keep a stack of lists and your place in each one.',
       approach='<p>The stack holds pairs of a list and an index. Before answering, settle the stack: pop finished lists and step into inner lists until the top points at a plain number. This is lazy, so it does no work for items you never ask for.</p>',
       time='O(1) amortised per number', space='O(d) for nesting depth d')
t.leet(355, 'x', 'p_twitter', title='Design Twitter', url='https://leetcode.com/problems/design-twitter/', diff='Medium',
       statement='<p>Design a small social feed with postTweet, follow, unfollow and getNewsFeed, which returns the 10 most recent tweet ids from the user and the people they follow.</p>',
       example='post(1, 5), feed(1)  →  [5]\nfollow(1, 2), post(2, 6), feed(1)  →  [6, 5]\nunfollow(1, 2), feed(1)  →  [5]',
       hint='A global clock orders all tweets. The feed is a merge of sorted lists.',
       approach='<p>Give each tweet a time from a global counter. Store each user\'s tweets in a list and their followees in a set. For the feed, only the newest 10 tweets of each person can matter. Merge them newest first with a max heap and stop at 10.</p>',
       time='O(f log f) per feed for f followees', space='O(users + tweets)')
t.leet(432, 'x', 'p_allone', title='All O`one Data Structure', url='https://leetcode.com/problems/all-oone-data-structure/', diff='Hard',
       statement='<p>Design a structure that counts strings. inc(key) adds 1, dec(key) subtracts 1 and removes the key at 0, and getMaxKey and getMinKey return a key with the largest and smallest count. All four must run in O(1) average time.</p>',
       example='inc hello, inc hello\ngetMaxKey() → hello, getMinKey() → hello\ninc leet\ngetMaxKey() → hello, getMinKey() → leet',
       hint='Group keys with the same count into a bucket, and keep buckets in a doubly linked list sorted by count.',
       approach='<p>Each bucket holds one count and the set of keys with that count. A hash map points every key at its bucket. inc moves a key to the next bucket, making it if needed, and dec moves it to the one before. Empty buckets are unlinked. The smallest count is right after the head and the largest right before the tail.</p>',
       time='O(1) per operation', space='O(n)')

# ---------------------------------------------------------------- page
PARTS = [
    dict(id='min-stack', emoji='🥞', title='Min stack: remember the smallest at every level', html='''
<p>Design questions ask you to build a small tool with a few operations, and each operation must be fast. Start with the operations, then pick the simplest structure that makes each one cheap. The first example is a stack that can also tell you its smallest item instantly. Searching the whole stack takes O(n). Instead, store the smallest value so far next to each item. When you pop, the smallest value of the items below is already written there.</p>
<div class="viz" data-viz="pk" data-pk="dsdmin"></div>
<div class="c3" data-k="minstack" data-label="Min stack with a minimum stored on every item"></div>
<div class="tip">Ask three things in any design question: which operations are needed, how fast each must be, and how much memory is fine. The answers usually point to one or two structures glued together.</div>
'''),
    dict(id='ring-buffer', emoji='⭕', title='Ring buffer: a fixed size queue that wraps around', html='''
<p>A fitness band keeps your last few heart readings, not every reading since you bought it. A <b>ring buffer</b> (or circular buffer) is an array of fixed size with a write position that wraps back to 0 at the end. When it is full, the newest reading overwrites the oldest one. No item ever moves, so adding is O(1), and the memory used never grows.</p>
<div class="viz" data-viz="pk" data-pk="dsdring"></div>
<div class="c3" data-k="ringbuffer" data-label="Ring buffer keeping the last 4 temperatures and their average"></div>
<span class="eq">write position = count mod size &nbsp;&nbsp;&nbsp; oldest item = (write position) mod size once full</span>
<div class="exam">Keyboards, sound cards and network cards use ring buffers to pass data between a fast producer and a slower reader. The Linux kernel has one called kfifo.</div>
'''),
    dict(id='round-robin', emoji='🔄', title='Round robin: take turns fairly', html='''
<p>At a birthday party, the cake is shared one slice per child in turn, so nobody waits forever. <b>Round robin</b> visits several lists in turn and takes one item from each. When a list runs out, it simply drops out of the rotation. A queue of lists makes this easy: take the front list, give out one item, and put the list at the back if it still has items.</p>
<div class="viz" data-viz="pk" data-pk="dsdrr"></div>
<div class="c3" data-k="roundrobin" data-label="Round robin iterator over several lists"></div>
<div class="tip">Operating systems share the CPU between programs in time slices like this, and load balancers such as nginx send requests to servers in round robin order by default.</div>
'''),
    dict(id='hit-counter', emoji='⏱️', title='Hit counter: count only the recent past', html='''
<p>A website wants to know how many visits it had in the last 10 seconds. Keep every visit time in a queue. When a new visit arrives, add it at the back and drop visits from the front that are too old. Times only grow, so a visit that leaves the window never comes back. This is called a <b>sliding window</b>, and each time is added once and removed once.</p>
<div class="viz" data-viz="pk" data-pk="dsdhits"></div>
<div class="c3" data-k="hitcounter" data-label="Hits in the last 10 seconds with a queue"></div>
<span class="eq">keep hit h only while h &gt; now − window</span>
'''),
    dict(id='rate-limiter', emoji='🪣', title='Rate limiter: the token bucket', html='''
<p>An app lets you send at most a few messages quickly, then slows you down. A <b>token bucket</b> does this. The bucket holds up to <b>capacity</b> tokens and gains <b>rate</b> tokens every second. Each request spends one token. With no token left, the request is denied. A full bucket lets a short burst through, and the rate sets the long term speed. We do not need a timer: each request first adds the tokens earned since the last request.</p>
<div class="viz" data-viz="pk" data-pk="dsdtoken"></div>
<div class="c3" data-k="tokenbucket" data-label="Token bucket with capacity 3 and 1 token per second"></div>
<span class="eq">tokens = min( capacity, tokens + (now − last) × rate )</span>
<div class="exam">Amazon API Gateway documents its request throttling as a token bucket. A leaky bucket is the close cousin that sends requests out at a steady pace instead.</div>
'''),
    dict(id='consistent-hashing', emoji='💍', title='Consistent hashing: share keys among servers', html='''
<p>A shop stores customer carts on several servers. The simple rule hash(key) mod n breaks when a server leaves, because n changes and almost every key moves. <b>Consistent hashing</b> places servers and keys on a circle by their hash. Each key belongs to the first server clockwise from it. When a server leaves, only its own keys move to the next server, and every other key stays where it was. Each server is placed several times as <b>virtual nodes</b> to spread the load more evenly.</p>
<div class="viz" data-viz="pk" data-pk="dsdhash"></div>
<div class="c3" data-k="ring" data-label="Consistent hashing on a ring of 360 positions"></div>
<div class="tip">Karger and others described consistent hashing in 1997 for web caches. Amazon\'s Dynamo paper (2007) and Apache Cassandra use it to spread data across machines.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay. LRU and LFU caches are already practised in Special structures.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Idea</th></tr>
<tr><td><a href="#lc155">155. Min Stack</a></td><td>Easy</td><td>minimum stored on every item</td></tr>
<tr><td><a href="#lc933">933. Number of Recent Calls</a></td><td>Easy</td><td>sliding window queue</td></tr>
<tr><td><a href="#lc1472">1472. Design Browser History</a></td><td>Medium</td><td>array with two pointers</td></tr>
<tr><td><a href="#lc284">284. Peeking Iterator</a></td><td>Medium</td><td>read one item early</td></tr>
<tr><td><a href="#lc641">641. Design Circular Deque</a></td><td>Hard</td><td>ring buffer with a front index</td></tr>
<tr><td><a href="#lc341">341. Flatten Nested List Iterator</a></td><td>Hard</td><td>stack of lists</td></tr>
<tr><td><a href="#lc355">355. Design Twitter</a></td><td>Expert</td><td>merge newest tweets with a heap</td></tr>
<tr><td><a href="#lc432">432. All O`one Data Structure</a></td><td>Expert</td><td>linked list of count buckets</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

  /* ---------- min stack ---------- */
  D.dsdmin = el => PK.widget(el, {
    title: 'Push and pop, the minimum is always ready', sub: 'Every item stores the smallest value at or below it. Write operations like "push 5, pop".',
    inputs: [{ k: 'ops', label: 'Operations', type: 'text', val: 'push 5, push 3, push 7, push 2, pop, pop, push 1', w: 300 }],
    random: () => { const o = []; let n = 0; for (let i = 0; i < 7; i++) { if (n > 0 && Math.random() < 0.35) { o.push('pop'); n--; } else { o.push('push ' + rnd(1, 20)); n++; } } return { ops: o.join(', ') }; },
    check: v => {
      const ops = String(v.ops).split(',').map(s => s.trim()).filter(Boolean);
      let n = 0;
      for (const o of ops) {
        if (/^push\s+-?\d{1,3}$/.test(o)) n++;
        else if (o === 'pop') { if (n === 0) return 'A pop needs something on the stack first.'; n--; }
        else return 'Use only "push number" or "pop", separated by commas.';
      }
      return ops.length >= 1 && ops.length <= 12 && n <= 7 ? '' : 'Give 1 to 12 operations and keep at most 7 items on the stack.';
    },
    frames: ({ ops }) => {
      const list = String(ops).split(',').map(s => s.trim()).filter(Boolean), st = [], F = [];
      const pic = (cls = {}) => [{ t: 'stack', label: 'Stack (value, smallest so far)', items: st.map(([v, m]) => `${v}  ·  min ${m}`), cls, top: 'top' }];
      F.push({ mood: 'think', msg: 'An empty stack. Every push will also write down the smallest value so far.', vars: { min: '—' }, layers: pic() });
      for (const o of list) {
        if (o === 'pop') {
          const [v] = st.pop();
          F.push({ mood: 'work', msg: `Pop ${v}. ${st.length ? `The item below already knows the minimum: <b>${st[st.length - 1][1]}</b>.` : 'The stack is empty now.'}`, vars: { min: st.length ? st[st.length - 1][1] : '—' }, layers: pic(st.length ? { [st.length - 1]: 'yes' } : {}) });
        } else {
          const v = Number(o.split(/\s+/)[1]), below = st.length ? st[st.length - 1][1] : v, m = Math.min(v, below);
          st.push([v, m]);
          F.push({ mood: m === v && st.length > 1 && v < below ? 'happy' : 'work', msg: st.length === 1 ? `Push ${v}. It is the only item, so the minimum is ${v}.` : `Push ${v}. The smaller of ${v} and the old minimum ${below} is <b>${m}</b>.`, vars: { min: m }, layers: pic({ [st.length - 1]: 'look' }) });
        }
      }
      F.push({ mood: 'wow', fx: 'rain', msg: st.length ? `getMin is just a look at the top item: <b>${st[st.length - 1][1]}</b>, in O(1).` : 'The stack ended empty. Every step took O(1) time.', vars: { min: st.length ? st[st.length - 1][1] : '—' }, layers: pic(st.length ? { [st.length - 1]: 'win' } : {}) });
      return F;
    }
  });

  /* ---------- ring buffer ---------- */
  D.dsdring = el => PK.widget(el, {
    title: 'Keep only the last few readings', sub: 'The write position wraps from the end back to 0. When full, the newest reading replaces the oldest.',
    inputs: [{ k: 'n', label: 'Size', type: 'num', val: 4, min: 2, max: 8 }, { k: 'v', label: 'Readings', type: 'list', val: '21, 23, 22, 26, 25, 24, 28', w: 220 }],
    random: () => ({ n: rnd(3, 5), v: Array.from({ length: rnd(6, 9) }, () => rnd(18, 32)) }),
    check: v => { const r = PK.parseList(v.v); return Number.isInteger(v.n) && v.n >= 2 && v.n <= 8 && r && r.length >= 1 && r.length <= 12 && r.every(x => Number.isInteger(x) && x >= -99 && x <= 999) ? '' : 'Size from 2 to 8, and 1 to 12 whole readings.'; },
    frames: ({ n, v }) => {
      const N = Number(n), vals = PK.parseList(v), buf = new Array(N).fill(''), F = [];
      let count = 0;
      const pic = (cls = {}) => {
        const w = count % N, ptr = { [w]: 'write' };
        if (count >= N) ptr[w] = 'write = oldest';
        return [{ t: 'row', label: `Buffer of size ${N}`, cells: buf.slice(), cls, ptr }];
      };
      F.push({ mood: 'think', msg: `An empty buffer with ${N} slots. The write position starts at 0.`, vars: { count: 0 }, layers: pic() });
      for (const x of vals) {
        const w = count % N, old = buf[w];
        buf[w] = x; count++;
        const kept = buf.filter(c => c !== ''), avg = kept.reduce((a, b) => a + b, 0) / kept.length;
        F.push({ mood: old === '' ? 'work' : 'look', msg: old === '' ? `Write ${x} into slot ${w}. Average of what we keep: ${avg.toFixed(2)}.` : `Full, so ${x} overwrites the oldest reading ${old} in slot ${w}. Average: <b>${avg.toFixed(2)}</b>.`, vars: { count, average: avg.toFixed(2) }, layers: pic({ [w]: old === '' ? 'yes' : 'mv' }) });
      }
      const kept = buf.filter(c => c !== '');
      F.push({ mood: 'wow', fx: 'rain', msg: `${vals.length} readings came in, but memory never grew past ${N} slots. Nothing was ever shifted.`, vars: { count, kept: kept.length }, layers: pic(Object.fromEntries(kept.map((_, i) => [i, 'done']))) });
      return F;
    }
  });

  /* ---------- round robin ---------- */
  D.dsdrr = el => PK.widget(el, {
    title: 'One item from each list, in turn', sub: 'Separate lists with a bar, like "1 2 | 3 4 5 6 | 7". Empty lists drop out of the turn order.',
    inputs: [{ k: 'l', label: 'Lists', type: 'text', val: '1 2 | 3 4 5 6 | 7', w: 220 }],
    random: () => ({ l: Array.from({ length: rnd(2, 4) }, () => Array.from({ length: rnd(1, 4) }, () => rnd(1, 99)).join(' ')).join(' | ') }),
    check: v => {
      const parts = String(v.l).split('|').map(s => s.trim().split(/\s+/).filter(Boolean));
      return parts.length >= 2 && parts.length <= 4 && parts.every(p => p.length >= 1 && p.length <= 6 && p.every(x => /^-?\d{1,3}$/.test(x))) ? '' : 'Give 2 to 4 lists of 1 to 6 numbers, separated by |.';
    },
    frames: ({ l }) => {
      const lists = String(l).split('|').map(s => s.trim().split(/\s+/).filter(Boolean).map(Number)), pos = lists.map(() => 0), out = [], F = [];
      const queue = lists.map((_, i) => i);
      const pic = (cls = {}, bcls = {}) => [
        { t: 'buckets', label: 'Lists', buckets: lists.map(x => x.slice()), blab: lists.map((_, i) => 'list ' + i), cls: Object.assign(Object.fromEntries(lists.flatMap((x, b) => x.map((_, i) => [b + ',' + i, i < pos[b] ? 'done' : '']))), cls), bcls },
        { t: 'row', label: 'Output', cells: out.length ? out.slice() : [''], cls: out.length ? { [out.length - 1]: 'yes' } : {}, idx: false },
        { t: 'row', label: 'Turn queue', cells: queue.length ? queue.map(i => 'list ' + i) : ['empty'], cls: queue.length ? { 0: 'look' } : {}, idx: false },
      ];
      F.push({ mood: 'think', msg: 'Put every list in a turn queue. Each turn takes one item from the list at the front.', vars: { taken: 0 }, layers: pic() });
      while (queue.length) {
        const b = queue.shift(), x = lists[b][pos[b]];
        out.push(x); pos[b]++;
        const more = pos[b] < lists[b].length;
        if (more) queue.push(b);
        F.push({ mood: 'work', msg: `List ${b} gives <b>${x}</b>. ${more ? 'It still has items, so it goes to the back of the queue.' : 'It is empty now, so it leaves the turn order.'}`, vars: { taken: out.length }, layers: pic({ [b + ',' + (pos[b] - 1)]: 'yes' }, { [b]: 'look' }) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Fair order: <b>${out.join(', ')}</b>. No list waited more than one round.`, vars: { taken: out.length }, layers: pic() });
      return F;
    }
  });

  /* ---------- hit counter ---------- */
  D.dsdhits = el => PK.widget(el, {
    title: 'Count the hits in the last few seconds', sub: 'New hits join at the back. Hits that are too old leave from the front.',
    inputs: [{ k: 'w', label: 'Window (s)', type: 'num', val: 10, min: 1, max: 60 }, { k: 'h', label: 'Hit times', type: 'list', val: '1, 2, 3, 10, 11, 12, 15, 25', w: 220 }],
    random: () => { let t = 0; return { w: rnd(5, 12), h: Array.from({ length: rnd(6, 10) }, () => (t += rnd(0, 6))) }; },
    check: v => { const h = PK.parseList(v.h); return Number.isInteger(v.w) && v.w >= 1 && v.w <= 60 && h && h.length >= 1 && h.length <= 14 && h.every((x, i) => Number.isInteger(x) && x >= 0 && x <= 999 && (i === 0 || x >= h[i - 1])) ? '' : 'Window from 1 to 60, and up to 14 hit times that never go down.'; },
    frames: ({ w, h }) => {
      const W = Number(w), hits = PK.parseList(h), F = [];
      let head = 0;
      const pic = (upto, cls = {}) => [{ t: 'row', label: 'All hits so far (faded ones left the window)', cells: hits.slice(0, upto).concat(new Array(hits.length - upto).fill('')), cls: Object.assign(Object.fromEntries(hits.slice(0, upto).map((_, i) => [i, i < head ? 'done' : 'yes'])), cls), ptr: upto ? { [head < upto ? head : upto - 1]: 'front' } : {} }];
      F.push({ mood: 'think', msg: `Window: the last ${W} seconds. The queue starts empty.`, vars: { count: 0 }, layers: pic(0) });
      hits.forEach((t, i) => {
        const before = head;
        while (hits[head] <= t - W) head++;
        const gone = hits.slice(before, head);
        F.push({ mood: gone.length ? 'look' : 'work', msg: `Hit at ${t}. ${gone.length ? `Drop ${gone.join(', ')}, which ${gone.length > 1 ? 'are' : 'is'} ${W} or more seconds old. ` : ''}<b>${i + 1 - head}</b> hits in the last ${W} seconds.`, vars: { count: i + 1 - head, now: t }, layers: pic(i + 1, Object.assign(Object.fromEntries(gone.map((_, k) => [before + k, 'no'])), { [i]: 'look' })) });
      });
      F.push({ mood: 'wow', fx: 'rain', msg: `Each hit joined once and left at most once, so the work is O(1) per hit on average.`, vars: { count: hits.length - head }, layers: pic(hits.length) });
      return F;
    }
  });

  /* ---------- token bucket ---------- */
  D.dsdtoken = el => PK.widget(el, {
    title: 'Spend a token per request', sub: 'Before each request, add the tokens earned since the last one, up to the capacity. No token means denied.',
    inputs: [{ k: 'c', label: 'Capacity', type: 'num', val: 3, min: 1, max: 8 }, { k: 'r', label: 'Tokens per second', type: 'num', val: 1, min: 0.5, max: 4 }, { k: 't', label: 'Request times (s)', type: 'list', val: '0, 0, 0, 0, 1, 1, 2.5, 5', w: 200 }],
    random: () => { let t = 0; return { c: rnd(2, 4), r: rnd(1, 2), t: Array.from({ length: rnd(6, 9) }, () => (t += rnd(0, 3) * 0.5)) }; },
    check: v => { const t = PK.parseList(v.t); return Number.isInteger(v.c) && v.c >= 1 && v.c <= 8 && v.r >= 0.5 && v.r <= 4 && t && t.length >= 1 && t.length <= 12 && t.every((x, i) => x >= 0 && x <= 99 && (i === 0 || x >= t[i - 1])) ? '' : 'Capacity 1 to 8, 0.5 to 4 tokens per second, and up to 12 request times that never go down.'; },
    frames: ({ c, r, t }) => {
      const C = Number(c), R = Number(r), times = PK.parseList(t), F = [], res = [];
      let tokens = C, last = 0;
      const bucket = () => Array.from({ length: C }, (_, i) => (tokens >= i + 1 ? '🪙' : tokens > i ? (tokens - i).toFixed(1) : ''));
      const pic = (bc = {}, rc = {}) => [
        { t: 'row', label: `Bucket (capacity ${C})`, cells: bucket(), cls: bc, idx: false },
        { t: 'row', label: 'Requests', cells: times.map(x => x + 's'), cls: Object.assign(Object.fromEntries(res.map((ok, i) => [i, ok ? 'yes' : 'no'])), rc), idx: false },
      ];
      F.push({ mood: 'think', msg: `The bucket starts full with ${C} token${C > 1 ? 's' : ''}. It gains ${R} per second.`, vars: { tokens: C }, layers: pic() });
      times.forEach((now, i) => {
        const earned = (now - last) * R;
        tokens = Math.min(C, tokens + earned); last = now;
        const ok = tokens >= 1;
        if (ok) tokens -= 1;
        res.push(ok);
        F.push({ mood: ok ? 'happy' : 'sad', fx: ok ? undefined : 'shake', msg: `${now}s: ${earned > 0 ? `${earned.toFixed(1)} token${earned === 1 ? '' : 's'} earned since the last request. ` : ''}${ok ? `Spend one, request <b>allowed</b>. ${tokens.toFixed(1)} left.` : `Less than one token, request <b>denied</b>.`}`, vars: { tokens: tokens.toFixed(1), allowed: res.filter(Boolean).length }, layers: pic({}, { [i]: ok ? 'yes' : 'no' }) });
      });
      const a = res.filter(Boolean).length;
      F.push({ mood: 'wow', fx: 'rain', msg: `<b>${a}</b> of ${times.length} requests allowed. The capacity allows a burst, and the rate sets the long term speed.`, vars: { allowed: a, denied: times.length - a }, layers: pic() });
      return F;
    }
  });

  /* ---------- consistent hashing ---------- */
  const hash = s => { let v = 0; for (const ch of s) v = (v * 31 + ch.charCodeAt(0)) % 360; return v; };
  D.dsdhash = el => PK.widget(el, {
    title: 'Walk clockwise to the next server', sub: 'Servers (2 virtual nodes each) and keys sit on a ring of 360 positions. A key belongs to the next server clockwise.',
    inputs: [{ k: 's', label: 'Servers', type: 'text', val: 'A, B, C', w: 110 }, { k: 'k', label: 'Keys', type: 'text', val: 'cat, dog, emu, fox, gnu, hen', w: 210 }, { k: 'x', label: 'Server that leaves', type: 'text', val: 'B', w: 60 }],
    random: () => { const s = ['A', 'B', 'C', 'D'].slice(0, rnd(3, 4)), pool = ['ant', 'bee', 'cow', 'elk', 'owl', 'pig', 'ram', 'yak', 'bat', 'jay']; const k = pool.sort(() => Math.random() - 0.5).slice(0, rnd(4, 6)); return { s: s.join(', '), k: k.join(', '), x: s[rnd(0, s.length - 1)] }; },
    check: v => {
      const s = String(v.s).split(',').map(x => x.trim()).filter(Boolean), k = String(v.k).split(',').map(x => x.trim()).filter(Boolean);
      if (s.length < 2 || s.length > 4 || new Set(s).size !== s.length || !s.every(x => /^[A-Za-z]$/.test(x))) return 'Give 2 to 4 different one letter server names.';
      if (k.length < 1 || k.length > 7 || new Set(k).size !== k.length || !k.every(x => /^[a-z]{1,4}$/.test(x))) return 'Give 1 to 7 different keys of 1 to 4 small letters.';
      return s.includes(String(v.x).trim()) ? '' : 'The server that leaves must be one of the servers.';
    },
    frames: ({ s, k, x }) => {
      const servers = String(s).split(',').map(y => y.trim()).filter(Boolean), keys = String(k).split(',').map(y => y.trim()).filter(Boolean), gone = String(x).trim(), F = [];
      const build = list => list.flatMap(sv => [0, 1].map(i => [hash(`${sv}#${i}`), sv])).sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1));
      const owner = (ring, key) => { const hv = hash(key), e = ring.find(([p]) => p >= hv); return (e || ring[0])[1]; };
      const view = (ring, own, cls = {}) => {
        const items = ring.map(([p, sv]) => ({ p, name: sv, srv: true })).concat(keys.map(key => ({ p: hash(key), name: key, srv: false }))).sort((a, b) => a.p - b.p || (a.srv ? 1 : -1));
        return [
          { t: 'row', label: 'Ring, in clockwise order (small number = position)', cells: items.map(it => (it.srv ? '🖥️' + it.name : it.name)), tag: Object.fromEntries(items.map((it, i) => [i, String(it.p)])), cls: Object.fromEntries(items.map((it, i) => [i, it.srv ? 'sel' : (cls[it.name] || '')])), idx: false },
          { t: 'buckets', label: 'Keys on each server', buckets: [...new Set(ring.map(e => e[1]))].sort().map(sv => keys.filter(key => own[key] === sv)), blab: [...new Set(ring.map(e => e[1]))].sort().map(sv => 'server ' + sv), cls: {} },
        ];
      };
      const ring = build(servers), own = {};
      F.push({ mood: 'think', msg: `Each server is hashed twice (${servers.map(sv => sv + '#0, ' + sv + '#1').join(', ')}) and placed on the ring. Then the keys are placed.`, vars: { servers: servers.length, keys: keys.length }, layers: view(ring, own) });
      for (const key of keys) {
        own[key] = owner(ring, key);
        F.push({ mood: 'work', msg: `${cap(key)} hashes to ${hash(key)}. The first server clockwise is <b>${own[key]}</b>${ring.every(([p]) => p < hash(key)) ? ' (we wrapped past 359 back to the start)' : ''}.`, vars: { key, position: hash(key), server: own[key] }, layers: view(ring, own, { [key]: 'look' }) });
      }
      const ring2 = build(servers.filter(sv => sv !== gone)), own2 = {};
      keys.forEach(key => { own2[key] = owner(ring2, key); });
      const moved = keys.filter(key => own[key] !== own2[key]), mark = Object.fromEntries(moved.map(key => [key, 'mv']));
      F.push({ mood: 'look', fx: 'shake', msg: `Server ${gone} leaves. Only its keys walk on to the next server: <b>${moved.length ? moved.join(', ') : 'none'}</b>.`, vars: { moved: moved.length }, layers: view(ring2, own2, mark) });
      F.push({ mood: 'wow', fx: 'rain', msg: `${moved.length} of ${keys.length} keys moved. With hash mod n, changing n from ${servers.length} to ${servers.length - 1} would move most keys.`, vars: { moved: moved.length, stayed: keys.length - moved.length }, layers: view(ring2, own2, Object.fromEntries(keys.map(key => [key, moved.includes(key) ? 'mv' : 'yes']))) });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Build the tool around its operations',
    'panels': [
        {'s': [['e', '🥞'], ['t', 'min on each item', {'b': 1}]], 'h': 'Min stack', 't': 'getMin in O(1).', 'more': 'Store extra facts.'},
        {'s': [['e', '⭕'], ['t', 'i mod size', {'b': 1}]], 'h': 'Ring buffer', 't': 'Fixed memory, no shifting.', 'more': 'Newest replaces oldest.'},
        {'s': [['e', '⏱️'], ['t', 'drop old hits', {'b': 1}]], 'h': 'Sliding window', 't': 'A queue of times.', 'more': 'Each hit leaves once.'},
        {'s': [['e', '🪣'], ['t', 'tokens + rate', {'b': 1}]], 'h': 'Token bucket', 't': 'Bursts, then a steady rate.', 'more': 'No timer needed.'},
    ],
    'remember': 'List the operations first, decide how fast each must be, then combine simple structures so every operation is cheap. Store extra facts with your data when it saves work later.',
}

REAL = [
    ['📱', 'Rate limits in apps and APIs', 'Login pages and public APIs use token buckets or sliding windows to stop one user from sending too many requests.'],
    ['🗄️', 'Databases spread over many machines', 'Amazon Dynamo and Apache Cassandra place data with consistent hashing, so adding or removing a machine moves only a small share of the data.'],
    ['🎧', 'Audio and keyboards', 'Sound cards, keyboards and network cards hand data over through ring buffers, so the reader and writer never wait on each other.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to designing data structures. You will build a min stack, a ring buffer, a round robin iterator, a sliding window hit counter, a token bucket rate limiter and consistent hashing, all small tools that real systems use every day.'},
    {'id': 'min-stack', 'h': 'Min stack', 'en': 'A min stack stores the smallest value so far next to every item. Push compares with the item below. Pop removes the pair, and the minimum below is still written there, so getMin is instant.'},
    {'id': 'ring-buffer', 'h': 'Ring buffer', 'en': 'A ring buffer is a fixed size array whose write position wraps back to zero. When it is full, the newest item overwrites the oldest. Nothing ever shifts, and memory never grows.'},
    {'id': 'round-robin', 'h': 'Round robin', 'en': 'Round robin takes one item from each list in turn. Keep the lists in a queue. Take from the front list, and put it at the back if it still has items.'},
    {'id': 'hit-counter', 'h': 'Hit counter', 'en': 'To count hits in the last few seconds, keep their times in a queue. Add new hits at the back and drop old hits from the front. Each hit joins once and leaves once.'},
    {'id': 'rate-limiter', 'h': 'Token bucket', 'en': 'A token bucket holds up to a capacity of tokens and gains them at a fixed rate. Each request spends one token. With no token, the request is denied. Tokens are topped up when a request arrives.'},
    {'id': 'consistent-hashing', 'h': 'Consistent hashing', 'en': 'Consistent hashing puts servers and keys on a ring. A key belongs to the next server clockwise. When a server leaves, only its own keys move.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode design problems, from min stack to the all O one structure. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each design, list the operations, decide how fast each one must be, and pick the structures that make every operation cheap.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'How does a min stack answer getMin in O(1)?', 'o': ['It sorts the stack', 'Each item stores the smallest value at or below it', 'It searches from the top', 'It keeps a heap'], 'a': 1, 'hint': 'Store extra facts with each item.', 'why': 'The top item already holds the minimum of the whole stack.'},
    {'lv': 'e', 'q': 'What happens when a full ring buffer receives a new item?', 'o': ['It grows', 'The newest item overwrites the oldest', 'It refuses the item', 'All items shift left'], 'a': 1, 'hint': 'It keeps only the last few.', 'why': 'The write position wraps around and lands on the oldest slot.'},
    {'lv': 'e', 'q': 'Round robin over [1, 2] and [3, 4, 5] gives which order?', 'o': ['1 2 3 4 5', '1 3 2 4 5', '3 4 5 1 2', '1 3 5 2 4'], 'a': 1, 'hint': 'One from each list in turn.', 'why': 'Take 1, 3, 2, 4, then only the second list is left, so 5.'},
    {'lv': 'e', 'q': 'In a token bucket, what does a request cost?', 'o': ['Nothing', 'One token', 'All tokens', 'One second'], 'a': 1, 'hint': 'No token means denied.', 'why': 'Each allowed request spends exactly one token.'},
    {'lv': 'm', 'q': 'Why can the hit counter use a queue?', 'o': ['Queues are small', 'Times only grow, so old hits always leave from the front', 'Hits are random', 'It needs sorting'], 'a': 1, 'hint': 'The oldest hit is always first.', 'why': 'Hits arrive in time order, so the oldest is at the front and leaves first.'},
    {'lv': 'm', 'q': 'A ring buffer of size 4 has received 9 items. Where does the 10th go?', 'o': ['Slot 0', 'Slot 1', 'Slot 2', 'Slot 3'], 'a': 1, 'hint': '9 mod 4.', 'why': 'Items are counted from 0, so the 10th item has count 9 and goes to slot 9 mod 4 = 1.'},
    {'lv': 'm', 'q': 'Why does the token bucket not need a timer?', 'o': ['Tokens never change', 'Each request first adds the tokens earned since the last request', 'The server counts seconds', 'It uses sleep'], 'a': 1, 'hint': 'Compute it when needed.', 'why': 'Elapsed time × rate tells you how many tokens to add, capped at the capacity.'},
    {'lv': 'm', 'q': 'What problem does consistent hashing fix compared with hash(key) mod n?', 'o': ['Slow hashing', 'Almost every key moving when n changes', 'Collisions', 'Memory use'], 'a': 1, 'hint': 'Think about a server leaving.', 'why': 'With mod n, changing n remaps most keys. On a ring, only the keys of the leaving server move.'},
    {'lv': 'h', 'q': 'Why give each server several virtual nodes on the ring?', 'o': ['To use more memory', 'To spread keys more evenly between servers', 'To make hashing faster', 'It is required by law'], 'a': 1, 'hint': 'One point per server can leave big gaps.', 'why': 'Many points per server cut the ring into smaller pieces, so the load evens out.'},
    {'lv': 'h', 'q': 'In Design Browser History, why keep an end pointer instead of deleting forward pages?', 'o': ['To save time: overwriting is O(1)', 'Deleting is not allowed', 'For security', 'To keep old pages forever'], 'a': 0, 'hint': 'What does visit do to forward pages?', 'why': 'Moving end hides the old forward pages instantly, and later visits overwrite them.'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'buf = [0] * 3\nfor i, x in enumerate([5, 6, 7, 8]):\n    buf[i % 3] = x\nprint(buf)', 'o': ['[5, 6, 7]', '[8, 6, 7]', '[6, 7, 8]', '[8, 7, 6]'], 'a': 1, 'hint': 'The 4th item goes to slot 3 mod 3.', 'why': '8 overwrites slot 0, so the buffer is [8, 6, 7].'},
    {'lv': 'h', 'q': 'A token bucket has capacity 5 and rate 2 per second. It is empty at t = 0. How many requests at t = 2 are allowed?', 'o': ['2', '4', '5', '1'], 'a': 1, 'hint': '2 seconds × 2 tokens.', 'why': '4 tokens are earned by t = 2, below the capacity of 5, so 4 requests pass.'},
    {'lv': 'x', 'q': 'In All O`one, why are count buckets kept in a doubly linked list?', 'o': ['To sort keys alphabetically', 'So inc and dec can step to the next or previous count in O(1)', 'To save memory', 'For hashing'], 'a': 1, 'hint': 'A key moves one count at a time.', 'why': 'The neighbouring bucket is one link away, and empty buckets are unlinked in O(1).'},
    {'lv': 'x', 'q': 'Why does the Design Twitter feed only look at the newest 10 tweets of each person?', 'o': ['LeetCode forbids more', 'Older tweets can never be among the 10 newest overall', 'To save memory', 'Tweets expire'], 'a': 1, 'hint': 'Each person\'s list is already sorted by time.', 'why': 'If a tweet has 10 newer tweets from the same person, it cannot make the top 10.'},
    {'lv': 'x', 'q': 'What is the main difference between a token bucket and a leaky bucket?', 'o': ['There is none', 'A token bucket allows bursts up to its capacity, a leaky bucket sends at a steady pace', 'A leaky bucket uses tokens', 'A token bucket loses data'], 'a': 1, 'hint': 'Think about a sudden rush of requests.', 'why': 'Saved tokens let a burst through at once, while a leaky bucket queues requests and drains them evenly.'},
    {'lv': 'x', 'q': 'With 4 servers on a consistent hash ring, about what share of keys moves when one leaves?', 'o': ['All of them', 'About a quarter', 'About half', 'None'], 'a': 1, 'hint': 'Only the leaving server\'s keys move.', 'why': 'If load is even, one server held about 1/4 of the keys, and only those move.'},
]

CALC = [
    {'lv': 'e', 'q': 'A ring buffer of size 5 has received 12 items. Which slot does the next item go to?', 'ans': '2', 'hint': '12 mod 5.', 'steps': ['<span class="eq">12 mod 5 = 2</span>']},
    {'lv': 'e', 'q': 'Min stack pushes 4, 7, 2, 9 and pops once. What is getMin?', 'ans': '2', 'hint': 'Only 9 left the stack.', 'steps': ['Minimums stored: 4, 4, 2, 2.', 'After popping 9 the top stores 2.']},
    {'lv': 'm', 'q': 'Hits at 1, 4, 9, 12, 15 with a 10 second window. How many count at t = 15?', 'ans': '3', 'hint': 'Keep hits greater than 15 − 10.', 'steps': ['Keep hits &gt; 5: 9, 12, 15.']},
    {'lv': 'm', 'q': 'A token bucket with capacity 3 and rate 1 per second starts full. Five requests arrive at t = 0. How many are denied?', 'ans': '2', 'hint': 'Only 3 tokens.', 'steps': ['3 allowed, then the bucket is empty.', '<span class="eq">5 − 3 = 2</span>']},
    {'lv': 'h', 'q': 'The same bucket is empty at t = 0. How many tokens does it hold at t = 2.5 if no requests arrive?', 'ans': '2.5', 'hint': 'Elapsed time × rate, capped at 3.', 'steps': ['<span class="eq">min(3, 0 + 2.5 × 1) = 2.5</span>']},
    {'lv': 'h', 'q': 'Using h(s) = (31 × h + code) mod 360 from 0, what does "ab" hash to? (a = 97, b = 98)', 'ans': '225', 'hint': 'First h = 97.', 'steps': ['After a: 97.', '<span class="eq">(97 × 31 + 98) mod 360 = 3105 mod 360 = 225</span>'] },
    {'lv': 'x', 'q': 'With hash(key) mod n, keys 0 to 11 on 4 servers. How many keys change server when n becomes 3?', 'ans': '9', 'hint': 'Compare k mod 4 with k mod 3 for each key.', 'steps': ['Same server for k = 0, 1, 2 only.', '<span class="eq">12 − 3 = 9</span> keys move.']},
    {'lv': 'x', 'q': 'A server allows 100 requests per minute with a bucket of capacity 20. What rate, in tokens per second, should the bucket refill at?', 'ans': '1.67', 'hint': '100 ÷ 60.', 'steps': ['<span class="eq">100 ÷ 60 ≈ 1.67</span> tokens per second.']},
]

TALK = {
    'min-stack': 'Design questions ask you to build a small tool with a few operations, and each one must be fast. Always start by listing the operations and how fast each must be. Our first tool is a stack that can also tell you its smallest item at any moment. Searching the stack every time would take too long. So we store an extra fact with every item: the smallest value at or below it. When we push a new value, we compare it with the minimum stored on the item underneath and keep the smaller one. When we pop, the pair disappears, and the item below still holds its own minimum, so nothing needs fixing. In the animation, pushing five, three, seven and two gives minimums five, three, three and two. After two pops, the minimum is three again, read straight from the top.',
    'ring-buffer': 'A fitness band remembers your last few heart readings, not every reading since the day you bought it. The structure behind that is a ring buffer. It is an ordinary array of fixed size, plus a write position. Each new reading goes into the slot at the write position, and the position moves one step forward. When it reaches the end, it wraps back to slot zero, which we get with the count modulo the size. Once the buffer is full, the next reading lands on the oldest one and replaces it. Nothing ever shifts, so adding is constant time, and the memory used never grows. In the animation, a buffer of four slots receives seven temperatures. The fifth reading, twenty five, overwrites twenty one, and the average always covers the last four.',
    'round-robin': 'At a birthday party, the cake is shared one slice per child in turn, so nobody waits forever. Round robin works the same way with lists. We want one item from the first list, then one from the second, then one from the third, and around again. When a list runs out, it simply leaves the rotation. The neat way to build this is a queue of lists. Take the list at the front of the queue, give out its next item, and if it still has items, put it at the back of the queue. Each step is constant time. In the animation, the lists one two, three four five six, and seven give the order one, three, seven, two, four, five, six. Operating systems share the processor between programs in a similar way.',
    'hit-counter': 'A website wants to show how many visits it had in the last ten seconds. Counting every visit since the start would be wrong, and scanning all of them each time would be slow. Instead, keep the visit times in a queue. When a new visit arrives, add its time at the back. Then look at the front. If the front visit is ten or more seconds old, it leaves the window, so remove it, and keep checking. The number of hits is the length of what remains. Because times only go up, a visit that leaves the window can never come back. Each time joins once and leaves once, so the work per hit is constant on average. In the animation, at time twenty five every earlier hit has left, so only one hit is counted.',
    'rate-limiter': 'Many apps let you send a few messages quickly, and then slow you down. A token bucket is the usual way to do that. Picture a bucket that holds a fixed number of tokens, called the capacity. Tokens drip in at a steady rate, say one per second, but the bucket never holds more than its capacity. Each request takes one token out. If there is no whole token left, the request is denied. A full bucket lets a short burst through, while the rate controls the speed over a long time. We do not need a clock ticking in the background. When a request arrives, we add the tokens earned since the last request, then decide. In the animation, three requests at time zero pass, the fourth is denied, and later requests pass as tokens build up again.',
    'consistent-hashing': 'An online shop keeps customer carts on several servers. The simple rule, hash the key and take it modulo the number of servers, works until a server leaves. Then the number changes and almost every cart moves to a new server, which is slow and wasteful. Consistent hashing fixes that. Imagine a ring with three hundred and sixty positions. Each server is hashed onto the ring, usually several times as virtual nodes, so the load is spread evenly. Each key is hashed onto the same ring, and belongs to the first server you meet walking clockwise. When a server leaves, only its own keys walk on to the next server, and every other key stays put. In the animation, server B leaves and only emu and fox move. Amazon Dynamo and Apache Cassandra place their data this way.',
    'leetcode': 'Here are eight LeetCode design problems for this chapter. The easy ones are min stack, which stores the minimum on every item, and number of recent calls, the sliding window queue from the hit counter lesson. The medium ones are design browser history, one array with a current pointer and an end pointer, and the peeking iterator, which reads one value early. The hard ones are the circular deque, a ring buffer that can grow at both ends, and the nested list iterator, which keeps a stack of lists and its place in each. The expert ones are design Twitter, which merges the newest tweets with a heap, and the all O one structure, which keeps buckets of equal counts in a doubly linked list. Every solution comes in Python, JavaScript, Java and TypeScript, and you can replay each one line by line.',
}

T = t.finish({
    'slug': 'design-structures', 'title': 'Designing Data Structures', 'short': 'Design structures', 'emoji': '🛠️', 'topic': 'design-structures', 'prefix': 'dsadesign',
    'module': ('🚀', 'Expert topics'),
    'lead': 'Build small tools that real systems rely on. Learn how to read a design question, then make a min stack, a ring buffer, a round robin iterator, a sliding window hit counter, a token bucket rate limiter and consistent hashing, each with every operation fast.',
    'desc': 'Data structure design for coding interviews: min stack, ring buffer, round robin iterator, sliding window hit counter, token bucket rate limiter and consistent hashing with virtual nodes, with eight LeetCode design problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 25,
    'summary': 'How to approach design questions, min stack, ring buffer, round robin, sliding window hit counter, token bucket rate limiter and consistent hashing. Eight LeetCode design problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['design data structure', 'data structure design', 'min stack', 'ring buffer', 'circular buffer', 'circular deque', 'round robin', 'hit counter', 'sliding window', 'rate limiter', 'token bucket', 'leaky bucket', 'consistent hashing', 'virtual nodes', 'browser history', 'peeking iterator', 'nested list iterator', 'design twitter', 'all o one'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('special-structures', 'special-structures', '🛗 Special structures'),
    'next': ('geometry', 'geometry', '📐 Computational geometry'),
})
