# Union find (disjoint set union) in depth: parent pointers, union by size and path compression,
# counting groups and finding cycles, weighted union find, offline queries and islands appearing on a grid.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('basic', py=r'''
parent = list(range(8))                         # at the start, everyone is their own leader


def find(x):
    while parent[x] != x:                       # climb until we reach a leader
        x = parent[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra == rb:
        return False                            # already in the same group
    parent[rb] = ra                             # one leader now follows the other
    return True


for a, b in [(1, 2), (3, 4), (2, 4), (6, 7)]:
    union(a, b)
    print(f"union({a}, {b})  parent = {parent}")
print("same group 1 and 3?", "yes" if find(1) == find(3) else "no")
print("same group 1 and 6?", "yes" if find(1) == find(6) else "no")
print("groups:", sum(1 for i in range(8) if find(i) == i))
''', js=r'''
const parent = Array.from({ length: 8 }, (_, i) => i);   // at the start, everyone leads themselves

function find(x) {
  while (parent[x] !== x) x = parent[x];          // climb until we reach a leader
  return x;
}

function union(a, b) {
  const ra = find(a), rb = find(b);
  if (ra === rb) return false;                    // already in the same group
  parent[rb] = ra;                                // one leader now follows the other
  return true;
}

for (const [a, b] of [[1, 2], [3, 4], [2, 4], [6, 7]]) {
  union(a, b);
  console.log(`union(${a}, ${b})  parent = [${parent.join(", ")}]`);
}
console.log("same group 1 and 3?", find(1) === find(3) ? "yes" : "no");
console.log("same group 1 and 6?", find(1) === find(6) ? "yes" : "no");
console.log("groups:", parent.filter((p, i) => find(i) === i).length);
''', java=r'''
import java.util.*;

public class UnionFindBasic {
    static int[] parent = new int[8];

    static int find(int x) {
        while (parent[x] != x) x = parent[x];         // climb until we reach a leader
        return x;
    }

    static boolean union(int a, int b) {
        int ra = find(a), rb = find(b);
        if (ra == rb) return false;                   // already in the same group
        parent[rb] = ra;                              // one leader now follows the other
        return true;
    }

    public static void main(String[] args) {
        for (int i = 0; i < 8; i++) parent[i] = i;    // at the start, everyone leads themselves
        int[][] pairs = {{1, 2}, {3, 4}, {2, 4}, {6, 7}};
        for (int[] p : pairs) {
            union(p[0], p[1]);
            System.out.println("union(" + p[0] + ", " + p[1] + ")  parent = " + Arrays.toString(parent));
        }
        System.out.println("same group 1 and 3? " + (find(1) == find(3) ? "yes" : "no"));
        System.out.println("same group 1 and 6? " + (find(1) == find(6) ? "yes" : "no"));
        int groups = 0;
        for (int i = 0; i < 8; i++) if (find(i) == i) groups++;
        System.out.println("groups: " + groups);
    }
}
''', ts=r'''
const link: number[] = Array.from({ length: 8 }, (_, i) => i);   // everyone leads themselves at first

function find(x: number): number {
  while (link[x] !== x) x = link[x];          // climb until we reach a leader
  return x;
}

function union(a: number, b: number): boolean {
  const ra = find(a), rb = find(b);
  if (ra === rb) return false;                    // already in the same group
  link[rb] = ra;                                // one leader now follows the other
  return true;
}

for (const [a, b] of [[1, 2], [3, 4], [2, 4], [6, 7]]) {
  union(a, b);
  console.log(`union(${a}, ${b})  parent = [${link.join(", ")}]`);
}
console.log("same group 1 and 3?", find(1) === find(3) ? "yes" : "no");
console.log("same group 1 and 6?", find(1) === find(6) ? "yes" : "no");
console.log("groups:", link.filter((p, i) => find(i) === i).length);
''')

t.code('fast', py=r'''
class DSU:
    def __init__(self, n, smart):
        self.parent = list(range(n))
        self.size = [1] * n
        self.smart = smart                      # True: union by size and path compression
        self.steps = 0

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
            self.steps += 1
        if self.smart:
            while self.parent[x] != root:       # path compression: point everyone at the root
                self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.smart and self.size[ra] < self.size[rb]:
            ra, rb = rb, ra                     # union by size: small tree goes under big tree
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]


n = 10
for smart in (False, True):
    d = DSU(n, smart)
    for i in range(n - 1):
        d.union(i + 1, i)                       # the worst order for a naive union find
    for _ in range(2):
        for i in range(n):
            d.find(i)
    print(f"{'smart' if smart else 'naive'}: {d.steps} climbing steps")
''', js=r'''
class DSU {
  constructor(n, smart) {
    this.parent = Array.from({ length: n }, (_, i) => i);
    this.size = new Array(n).fill(1);
    this.smart = smart;                            // true: union by size and path compression
    this.steps = 0;
  }

  find(x) {
    let root = x;
    while (this.parent[root] !== root) { root = this.parent[root]; this.steps++; }
    if (this.smart) {
      while (this.parent[x] !== root) { const next = this.parent[x]; this.parent[x] = root; x = next; }   // compress
    }
    return root;
  }

  union(a, b) {
    let ra = this.find(a), rb = this.find(b);
    if (ra === rb) return;
    if (this.smart && this.size[ra] < this.size[rb]) [ra, rb] = [rb, ra];   // small under big
    this.parent[rb] = ra;
    this.size[ra] += this.size[rb];
  }
}

const n = 10;
for (const smart of [false, true]) {
  const d = new DSU(n, smart);
  for (let i = 0; i < n - 1; i++) d.union(i + 1, i);   // the worst order for a naive union find
  for (let r = 0; r < 2; r++) for (let i = 0; i < n; i++) d.find(i);
  console.log(`${smart ? "smart" : "naive"}: ${d.steps} climbing steps`);
}
''', java=r'''
public class UnionFindFast {
    static class DSU {
        int[] parent, size;
        boolean smart;                                  // true: union by size and path compression
        int steps = 0;

        DSU(int n, boolean smart) {
            parent = new int[n];
            size = new int[n];
            for (int i = 0; i < n; i++) { parent[i] = i; size[i] = 1; }
            this.smart = smart;
        }

        int find(int x) {
            int root = x;
            while (parent[root] != root) { root = parent[root]; steps++; }
            if (smart) while (parent[x] != root) { int next = parent[x]; parent[x] = root; x = next; }   // compress
            return root;
        }

        void union(int a, int b) {
            int ra = find(a), rb = find(b);
            if (ra == rb) return;
            if (smart && size[ra] < size[rb]) { int t = ra; ra = rb; rb = t; }   // small under big
            parent[rb] = ra;
            size[ra] += size[rb];
        }
    }

    public static void main(String[] args) {
        int n = 10;
        for (boolean smart : new boolean[]{false, true}) {
            DSU d = new DSU(n, smart);
            for (int i = 0; i < n - 1; i++) d.union(i + 1, i);   // the worst order for a naive union find
            for (int r = 0; r < 2; r++) for (int i = 0; i < n; i++) d.find(i);
            System.out.println((smart ? "smart" : "naive") + ": " + d.steps + " climbing steps");
        }
    }
}
''', ts=r'''
class DSU {
  parent: number[];
  size: number[];
  smart: boolean;                                  // true: union by size and path compression
  steps = 0;

  constructor(n: number, smart: boolean) {
    this.parent = Array.from({ length: n }, (_, i) => i);
    this.size = new Array(n).fill(1);
    this.smart = smart;
  }

  find(x: number): number {
    let root = x;
    while (this.parent[root] !== root) { root = this.parent[root]; this.steps++; }
    if (this.smart) {
      while (this.parent[x] !== root) { const next = this.parent[x]; this.parent[x] = root; x = next; }   // compress
    }
    return root;
  }

  union(a: number, b: number): void {
    let ra = this.find(a), rb = this.find(b);
    if (ra === rb) return;
    if (this.smart && this.size[ra] < this.size[rb]) [ra, rb] = [rb, ra];   // small under big
    this.parent[rb] = ra;
    this.size[ra] += this.size[rb];
  }
}

const n = 10;
for (const smart of [false, true]) {
  const d = new DSU(n, smart);
  for (let i = 0; i < n - 1; i++) d.union(i + 1, i);   // the worst order for a naive union find
  for (let r = 0; r < 2; r++) for (let i = 0; i < n; i++) d.find(i);
  console.log(`${smart ? "smart" : "naive"}: ${d.steps} climbing steps`);
}
''')

t.code('cycles', py=r'''
def find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]           # path halving: skip every other step
        x = parent[x]
    return x


n = 7
edges = [(0, 1), (1, 2), (3, 4), (2, 0), (5, 6), (4, 6)]
parent = list(range(n))
groups = n
for a, b in edges:
    ra, rb = find(parent, a), find(parent, b)
    if ra == rb:
        print(f"edge {a}-{b} closes a cycle")   # both ends were already connected
    else:
        parent[rb] = ra
        groups -= 1                             # two groups became one
        print(f"edge {a}-{b} joins two groups, {groups} groups left")
''', js=r'''
function find(parent, x) {
  while (parent[x] !== x) {
    parent[x] = parent[parent[x]];               // path halving: skip every other step
    x = parent[x];
  }
  return x;
}

const n = 7;
const edges = [[0, 1], [1, 2], [3, 4], [2, 0], [5, 6], [4, 6]];
const parent = Array.from({ length: n }, (_, i) => i);
let groups = n;
for (const [a, b] of edges) {
  const ra = find(parent, a), rb = find(parent, b);
  if (ra === rb) console.log(`edge ${a}-${b} closes a cycle`);   // both ends already connected
  else {
    parent[rb] = ra;
    groups--;                                    // two groups became one
    console.log(`edge ${a}-${b} joins two groups, ${groups} groups left`);
  }
}
''', java=r'''
public class CyclesAndGroups {
    static int find(int[] parent, int x) {
        while (parent[x] != x) {
            parent[x] = parent[parent[x]];               // path halving: skip every other step
            x = parent[x];
        }
        return x;
    }

    public static void main(String[] args) {
        int n = 7;
        int[][] edges = {{0, 1}, {1, 2}, {3, 4}, {2, 0}, {5, 6}, {4, 6}};
        int[] parent = new int[n];
        for (int i = 0; i < n; i++) parent[i] = i;
        int groups = n;
        for (int[] e : edges) {
            int ra = find(parent, e[0]), rb = find(parent, e[1]);
            if (ra == rb) System.out.println("edge " + e[0] + "-" + e[1] + " closes a cycle");
            else {
                parent[rb] = ra;
                groups--;                                // two groups became one
                System.out.println("edge " + e[0] + "-" + e[1] + " joins two groups, " + groups + " groups left");
            }
        }
    }
}
''', ts=r'''
function find(link: number[], x: number): number {
  while (link[x] !== x) {
    link[x] = link[link[x]];               // path halving: skip every other step
    x = link[x];
  }
  return x;
}

const n = 7;
const edges: [number, number][] = [[0, 1], [1, 2], [3, 4], [2, 0], [5, 6], [4, 6]];
const link: number[] = Array.from({ length: n }, (_, i) => i);
let groups = n;
for (const [a, b] of edges) {
  const ra = find(link, a), rb = find(link, b);
  if (ra === rb) console.log(`edge ${a}-${b} closes a cycle`);   // both ends already connected
  else {
    link[rb] = ra;
    groups--;                                    // two groups became one
    console.log(`edge ${a}-${b} joins two groups, ${groups} groups left`);
  }
}
''')

t.code('weighted', py=r'''
parent, weight = {}, {}                         # weight[x] = x divided by parent[x]


def find(x):
    if parent.setdefault(x, x) != x:
        weight.setdefault(x, 1.0)
        root = find(parent[x])
        weight[x] *= weight[parent[x]]          # now weight[x] = x divided by the root
        parent[x] = root
    weight.setdefault(x, 1.0)
    return parent[x]


def union(a, b, ratio):                         # we learn that a divided by b equals ratio
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[ra] = rb
        weight[ra] = ratio * weight[b] / weight[a]


def ask(a, b):
    if a not in parent or b not in parent or find(a) != find(b):
        return -1.0
    return weight[a] / weight[b]


union("cake", "bun", 4.0)                       # one cake costs as much as 4 buns
union("bun", "candy", 2.5)                      # one bun costs as much as 2.5 candies
union("juice", "candy", 3.0)
for a, b in [("cake", "candy"), ("candy", "cake"), ("cake", "juice"), ("cake", "tea")]:
    print(f"{a} / {b} = {ask(a, b):.3f}")
''', js=r'''
const parent = new Map(), weight = new Map();    // weight(x) = x divided by parent(x)

function find(x) {
  if (!parent.has(x)) { parent.set(x, x); weight.set(x, 1); }
  if (parent.get(x) !== x) {
    const p = parent.get(x), root = find(p);
    weight.set(x, weight.get(x) * weight.get(p));  // now weight(x) = x divided by the root
    parent.set(x, root);
  }
  return parent.get(x);
}

function union(a, b, ratio) {                    // we learn that a divided by b equals ratio
  const ra = find(a), rb = find(b);
  if (ra !== rb) { parent.set(ra, rb); weight.set(ra, ratio * weight.get(b) / weight.get(a)); }
}

function ask(a, b) {
  if (!parent.has(a) || !parent.has(b) || find(a) !== find(b)) return -1;
  return weight.get(a) / weight.get(b);
}

union("cake", "bun", 4);                         // one cake costs as much as 4 buns
union("bun", "candy", 2.5);                      // one bun costs as much as 2.5 candies
union("juice", "candy", 3);
for (const [a, b] of [["cake", "candy"], ["candy", "cake"], ["cake", "juice"], ["cake", "tea"]])
  console.log(`${a} / ${b} = ${ask(a, b).toFixed(3)}`);
''', java=r'''
import java.util.*;

public class WeightedUnionFind {
    static Map<String, String> parent = new HashMap<>();
    static Map<String, Double> weight = new HashMap<>();   // weight(x) = x divided by parent(x)

    static String find(String x) {
        if (!parent.containsKey(x)) { parent.put(x, x); weight.put(x, 1.0); }
        if (!parent.get(x).equals(x)) {
            String p = parent.get(x), root = find(p);
            weight.put(x, weight.get(x) * weight.get(p));    // now weight(x) = x divided by the root
            parent.put(x, root);
        }
        return parent.get(x);
    }

    static void union(String a, String b, double ratio) {   // we learn that a divided by b equals ratio
        String ra = find(a), rb = find(b);
        if (!ra.equals(rb)) { parent.put(ra, rb); weight.put(ra, ratio * weight.get(b) / weight.get(a)); }
    }

    static double ask(String a, String b) {
        if (!parent.containsKey(a) || !parent.containsKey(b) || !find(a).equals(find(b))) return -1.0;
        return weight.get(a) / weight.get(b);
    }

    public static void main(String[] args) {
        union("cake", "bun", 4.0);                          // one cake costs as much as 4 buns
        union("bun", "candy", 2.5);                         // one bun costs as much as 2.5 candies
        union("juice", "candy", 3.0);
        String[][] qs = {{"cake", "candy"}, {"candy", "cake"}, {"cake", "juice"}, {"cake", "tea"}};
        for (String[] q : qs) System.out.println(q[0] + " / " + q[1] + " = " + String.format("%.3f", ask(q[0], q[1])));
    }
}
''', ts=r'''
const link = new Map<string, string>(), weight = new Map<string, number>();   // x divided by link(x)

function find(x: string): string {
  if (!link.has(x)) { link.set(x, x); weight.set(x, 1); }
  if (link.get(x) !== x) {
    const p = link.get(x)!, root = find(p);
    weight.set(x, weight.get(x)! * weight.get(p)!);   // now weight(x) = x divided by the root
    link.set(x, root);
  }
  return link.get(x)!;
}

function union(a: string, b: string, ratio: number): void {   // a divided by b equals ratio
  const ra = find(a), rb = find(b);
  if (ra !== rb) { link.set(ra, rb); weight.set(ra, ratio * weight.get(b)! / weight.get(a)!); }
}

function ask(a: string, b: string): number {
  if (!link.has(a) || !link.has(b) || find(a) !== find(b)) return -1;
  return weight.get(a)! / weight.get(b)!;
}

union("cake", "bun", 4);                         // one cake costs as much as 4 buns
union("bun", "candy", 2.5);                      // one bun costs as much as 2.5 candies
union("juice", "candy", 3);
for (const [a, b] of [["cake", "candy"], ["candy", "cake"], ["cake", "juice"], ["cake", "tea"]])
  console.log(`${a} / ${b} = ${ask(a, b).toFixed(3)}`);
''')

t.code('offline', py=r'''
roads = [(0, 1, 30), (1, 2, 50), (2, 3, 20), (3, 4, 70), (0, 4, 90)]   # town, town, height limit
trucks = [(0, 2, 40), (0, 3, 60), (4, 2, 80), (1, 4, 100)]              # from, to, truck height


def find(p, x):
    while p[x] != x:
        p[x] = p[p[x]]
        x = p[x]
    return x


parent = list(range(5))
order = sorted(range(len(trucks)), key=lambda i: trucks[i][2])   # answer short trucks first
roads.sort(key=lambda r: r[2])
answer, k = [""] * len(trucks), 0
for i in order:
    a, b, h = trucks[i]
    while k < len(roads) and roads[k][2] < h:   # open every road whose limit is below the truck
        parent[find(parent, roads[k][0])] = find(parent, roads[k][1])
        k += 1
    answer[i] = "yes" if find(parent, a) == find(parent, b) else "no"
for (a, b, h), ans in zip(trucks, answer):
    print(f"truck of height {h} from {a} to {b}, only roads under {h}: {ans}")
''', js=r'''
const roads = [[0, 1, 30], [1, 2, 50], [2, 3, 20], [3, 4, 70], [0, 4, 90]];   // town, town, limit
const trucks = [[0, 2, 40], [0, 3, 60], [4, 2, 80], [1, 4, 100]];             // from, to, height

function find(p, x) {
  while (p[x] !== x) { p[x] = p[p[x]]; x = p[x]; }
  return x;
}

const parent = [0, 1, 2, 3, 4];
const order = trucks.map((_, i) => i).sort((i, j) => trucks[i][2] - trucks[j][2]);   // short trucks first
roads.sort((r, s) => r[2] - s[2]);
const answer = new Array(trucks.length).fill("");
let k = 0;
for (const i of order) {
  const [a, b, h] = trucks[i];
  while (k < roads.length && roads[k][2] < h) {  // open every road whose limit is below the truck
    parent[find(parent, roads[k][0])] = find(parent, roads[k][1]);
    k++;
  }
  answer[i] = find(parent, a) === find(parent, b) ? "yes" : "no";
}
trucks.forEach(([a, b, h], i) => console.log(`truck of height ${h} from ${a} to ${b}, only roads under ${h}: ${answer[i]}`));
''', java=r'''
import java.util.*;

public class OfflineQueries {
    static int find(int[] p, int x) {
        while (p[x] != x) { p[x] = p[p[x]]; x = p[x]; }
        return x;
    }

    public static void main(String[] args) {
        int[][] roads = {{0, 1, 30}, {1, 2, 50}, {2, 3, 20}, {3, 4, 70}, {0, 4, 90}};   // town, town, limit
        int[][] trucks = {{0, 2, 40}, {0, 3, 60}, {4, 2, 80}, {1, 4, 100}};             // from, to, height
        int[] parent = {0, 1, 2, 3, 4};
        Integer[] order = {0, 1, 2, 3};
        Arrays.sort(order, (i, j) -> trucks[i][2] - trucks[j][2]);   // answer short trucks first
        Arrays.sort(roads, (r, s) -> r[2] - s[2]);
        String[] answer = new String[trucks.length];
        int k = 0;
        for (int i : order) {
            int a = trucks[i][0], b = trucks[i][1], h = trucks[i][2];
            while (k < roads.length && roads[k][2] < h) {   // open every road whose limit is below the truck
                parent[find(parent, roads[k][0])] = find(parent, roads[k][1]);
                k++;
            }
            answer[i] = find(parent, a) == find(parent, b) ? "yes" : "no";
        }
        for (int i = 0; i < trucks.length; i++)
            System.out.println("truck of height " + trucks[i][2] + " from " + trucks[i][0] + " to " + trucks[i][1] + ", only roads under " + trucks[i][2] + ": " + answer[i]);
    }
}
''', ts=r'''
const roads: number[][] = [[0, 1, 30], [1, 2, 50], [2, 3, 20], [3, 4, 70], [0, 4, 90]];   // limit last
const trucks: number[][] = [[0, 2, 40], [0, 3, 60], [4, 2, 80], [1, 4, 100]];             // height last

function find(p: number[], x: number): number {
  while (p[x] !== x) { p[x] = p[p[x]]; x = p[x]; }
  return x;
}

const link: number[] = [0, 1, 2, 3, 4];
const order = trucks.map((_, i) => i).sort((i, j) => trucks[i][2] - trucks[j][2]);   // short trucks first
roads.sort((r, s) => r[2] - s[2]);
const answer: string[] = new Array(trucks.length).fill("");
let k = 0;
for (const i of order) {
  const [a, b, h] = trucks[i];
  while (k < roads.length && roads[k][2] < h) {  // open every road whose limit is below the truck
    link[find(link, roads[k][0])] = find(link, roads[k][1]);
    k++;
  }
  answer[i] = find(link, a) === find(link, b) ? "yes" : "no";
}
trucks.forEach(([a, b, h], i) => console.log(`truck of height ${h} from ${a} to ${b}, only roads under ${h}: ${answer[i]}`));
''')

t.code('islands', py=r'''
ROWS, COLS = 3, 4
parent = {}                                     # only land cells are in the structure


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


islands = 0
for r, c in [(0, 0), (0, 1), (1, 2), (2, 1), (1, 1), (2, 3)]:
    cell = r * COLS + c
    parent[cell] = cell
    islands += 1                                # new land starts as its own island
    for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
        nb = nr * COLS + nc
        if 0 <= nr < ROWS and 0 <= nc < COLS and nb in parent:
            a, b = find(cell), find(nb)
            if a != b:
                parent[b] = a
                islands -= 1                    # it touched another island: two became one
    print(f"land at ({r}, {c}): {islands} island{'s' if islands != 1 else ''}")
''', js=r'''
const ROWS = 3, COLS = 4;
const parent = new Map();                        // only land cells are in the structure

function find(x) {
  while (parent.get(x) !== x) { parent.set(x, parent.get(parent.get(x))); x = parent.get(x); }
  return x;
}

let islands = 0;
for (const [r, c] of [[0, 0], [0, 1], [1, 2], [2, 1], [1, 1], [2, 3]]) {
  const cell = r * COLS + c;
  parent.set(cell, cell);
  islands++;                                     // new land starts as its own island
  for (const [nr, nc] of [[r + 1, c], [r - 1, c], [r, c + 1], [r, c - 1]]) {
    const nb = nr * COLS + nc;
    if (nr >= 0 && nr < ROWS && nc >= 0 && nc < COLS && parent.has(nb)) {
      const a = find(cell), b = find(nb);
      if (a !== b) { parent.set(b, a); islands--; }   // it touched another island: two became one
    }
  }
  console.log(`land at (${r}, ${c}): ${islands} island${islands !== 1 ? "s" : ""}`);
}
''', java=r'''
import java.util.*;

public class IslandsAppearing {
    static final int ROWS = 3, COLS = 4;
    static Map<Integer, Integer> parent = new HashMap<>();   // only land cells are in the structure

    static int find(int x) {
        while (parent.get(x) != x) { parent.put(x, parent.get(parent.get(x))); x = parent.get(x); }
        return x;
    }

    public static void main(String[] args) {
        int islands = 0;
        int[][] land = {{0, 0}, {0, 1}, {1, 2}, {2, 1}, {1, 1}, {2, 3}};
        for (int[] p : land) {
            int r = p[0], c = p[1], cell = r * COLS + c;
            parent.put(cell, cell);
            islands++;                                     // new land starts as its own island
            int[][] next = {{r + 1, c}, {r - 1, c}, {r, c + 1}, {r, c - 1}};
            for (int[] q : next) {
                int nb = q[0] * COLS + q[1];
                if (q[0] >= 0 && q[0] < ROWS && q[1] >= 0 && q[1] < COLS && parent.containsKey(nb)) {
                    int a = find(cell), b = find(nb);
                    if (a != b) { parent.put(b, a); islands--; }   // two islands became one
                }
            }
            System.out.println("land at (" + r + ", " + c + "): " + islands + " island" + (islands != 1 ? "s" : ""));
        }
    }
}
''', ts=r'''
const ROWS = 3, COLS = 4;
const link = new Map<number, number>();        // only land cells are in the structure

function find(x: number): number {
  while (link.get(x) !== x) { link.set(x, link.get(link.get(x)!)!); x = link.get(x)!; }
  return x;
}

let islands = 0;
for (const [r, c] of [[0, 0], [0, 1], [1, 2], [2, 1], [1, 1], [2, 3]]) {
  const cell = r * COLS + c;
  link.set(cell, cell);
  islands++;                                     // new land starts as its own island
  for (const [nr, nc] of [[r + 1, c], [r - 1, c], [r, c + 1], [r, c - 1]]) {
    const nb = nr * COLS + nc;
    if (nr >= 0 && nr < ROWS && nc >= 0 && nc < COLS && link.has(nb)) {
      const a = find(cell), b = find(nb);
      if (a !== b) { link.set(b, a); islands--; }   // it touched another island: two became one
    }
  }
  console.log(`land at (${r}, ${c}): ${islands} island${islands !== 1 ? "s" : ""}`);
}
''')

# ---------------------------------------------------------------- LeetCode programs
DSU_PY = '''class DSU:
    def __init__(self, n):
        self.link = list(range(n))
        self.size = [1] * n

    def find(self, x):
        while self.link[x] != x:
            self.link[x] = self.link[self.link[x]]   # path halving
            x = self.link[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra                     # union by size
        self.link[rb] = ra
        self.size[ra] += self.size[rb]
        return True
'''
DSU_JS = '''class DSU {
  constructor(n) { this.link = Array.from({ length: n }, (_, i) => i); this.size = new Array(n).fill(1); }
  find(x) {
    while (this.link[x] !== x) { this.link[x] = this.link[this.link[x]]; x = this.link[x]; }   // halving
    return x;
  }
  union(a, b) {
    let ra = this.find(a), rb = this.find(b);
    if (ra === rb) return false;
    if (this.size[ra] < this.size[rb]) [ra, rb] = [rb, ra];   // union by size
    this.link[rb] = ra;
    this.size[ra] += this.size[rb];
    return true;
  }
}
'''
DSU_JAVA = '''    static class DSU {
        int[] link, size;
        DSU(int n) { link = new int[n]; size = new int[n]; for (int i = 0; i < n; i++) { link[i] = i; size[i] = 1; } }
        int find(int x) {
            while (link[x] != x) { link[x] = link[link[x]]; x = link[x]; }   // path halving
            return x;
        }
        boolean union(int a, int b) {
            int ra = find(a), rb = find(b);
            if (ra == rb) return false;
            if (size[ra] < size[rb]) { int t = ra; ra = rb; rb = t; }   // union by size
            link[rb] = ra;
            size[ra] += size[rb];
            return true;
        }
    }
'''
DSU_TS = '''class DSU {
  link: number[];
  size: number[];
  constructor(n: number) { this.link = Array.from({ length: n }, (_, i) => i); this.size = new Array(n).fill(1); }
  find(x: number): number {
    while (this.link[x] !== x) { this.link[x] = this.link[this.link[x]]; x = this.link[x]; }   // halving
    return x;
  }
  union(a: number, b: number): boolean {
    let ra = this.find(a), rb = this.find(b);
    if (ra === rb) return false;
    if (this.size[ra] < this.size[rb]) [ra, rb] = [rb, ra];   // union by size
    this.link[rb] = ra;
    this.size[ra] += this.size[rb];
    return true;
  }
}
'''

t.code('p_path', py=DSU_PY + r'''

def valid_path(n, edges, source, destination):
    d = DSU(n)
    for a, b in edges:
        d.union(a, b)
    return d.find(source) == d.find(destination)


print(str(valid_path(3, [[0, 1], [1, 2], [2, 0]], 0, 2)).lower())
print(str(valid_path(6, [[0, 1], [0, 2], [3, 5], [5, 4], [4, 3]], 0, 5)).lower())
''', js=DSU_JS + r'''
function validPath(n, edges, source, destination) {
  const d = new DSU(n);
  for (const [a, b] of edges) d.union(a, b);
  return d.find(source) === d.find(destination);
}

console.log(validPath(3, [[0, 1], [1, 2], [2, 0]], 0, 2));
console.log(validPath(6, [[0, 1], [0, 2], [3, 5], [5, 4], [4, 3]], 0, 5));
''', java=r'''
public class FindPathExists {
''' + DSU_JAVA + r'''
    static boolean validPath(int n, int[][] edges, int source, int destination) {
        DSU d = new DSU(n);
        for (int[] e : edges) d.union(e[0], e[1]);
        return d.find(source) == d.find(destination);
    }

    public static void main(String[] args) {
        System.out.println(validPath(3, new int[][]{{0, 1}, {1, 2}, {2, 0}}, 0, 2));
        System.out.println(validPath(6, new int[][]{{0, 1}, {0, 2}, {3, 5}, {5, 4}, {4, 3}}, 0, 5));
    }
}
''', ts=DSU_TS + r'''
function validPath(n: number, edges: number[][], source: number, destination: number): boolean {
  const d = new DSU(n);
  for (const [a, b] of edges) d.union(a, b);
  return d.find(source) === d.find(destination);
}

console.log(validPath(3, [[0, 1], [1, 2], [2, 0]], 0, 2));
console.log(validPath(6, [[0, 1], [0, 2], [3, 5], [5, 4], [4, 3]], 0, 5));
''')

t.code('p_provinces', py=DSU_PY + r'''

def find_circle_num(is_connected):
    n = len(is_connected)
    d, groups = DSU(n), n
    for i in range(n):
        for j in range(i + 1, n):               # the matrix is symmetric, half is enough
            if is_connected[i][j] and d.union(i, j):
                groups -= 1
    return groups


print(find_circle_num([[1, 1, 0], [1, 1, 0], [0, 0, 1]]))
print(find_circle_num([[1, 0, 0], [0, 1, 0], [0, 0, 1]]))
''', js=DSU_JS + r'''
function findCircleNum(isConnected) {
  const n = isConnected.length, d = new DSU(n);
  let groups = n;
  for (let i = 0; i < n; i++)
    for (let j = i + 1; j < n; j++)              // the matrix is symmetric, half is enough
      if (isConnected[i][j] && d.union(i, j)) groups--;
  return groups;
}

console.log(findCircleNum([[1, 1, 0], [1, 1, 0], [0, 0, 1]]));
console.log(findCircleNum([[1, 0, 0], [0, 1, 0], [0, 0, 1]]));
''', java=r'''
public class NumberOfProvinces {
''' + DSU_JAVA + r'''
    static int findCircleNum(int[][] isConnected) {
        int n = isConnected.length, groups = n;
        DSU d = new DSU(n);
        for (int i = 0; i < n; i++)
            for (int j = i + 1; j < n; j++)                // the matrix is symmetric, half is enough
                if (isConnected[i][j] == 1 && d.union(i, j)) groups--;
        return groups;
    }

    public static void main(String[] args) {
        System.out.println(findCircleNum(new int[][]{{1, 1, 0}, {1, 1, 0}, {0, 0, 1}}));
        System.out.println(findCircleNum(new int[][]{{1, 0, 0}, {0, 1, 0}, {0, 0, 1}}));
    }
}
''', ts=DSU_TS + r'''
function findCircleNum(isConnected: number[][]): number {
  const n = isConnected.length, d = new DSU(n);
  let groups = n;
  for (let i = 0; i < n; i++)
    for (let j = i + 1; j < n; j++)              // the matrix is symmetric, half is enough
      if (isConnected[i][j] && d.union(i, j)) groups--;
  return groups;
}

console.log(findCircleNum([[1, 1, 0], [1, 1, 0], [0, 0, 1]]));
console.log(findCircleNum([[1, 0, 0], [0, 1, 0], [0, 0, 1]]));
''')

t.code('p_redundant', py=DSU_PY + r'''

def find_redundant_connection(edges):
    d = DSU(len(edges) + 1)
    for a, b in edges:
        if not d.union(a, b):                   # both ends already connected: this edge makes the cycle
            return [a, b]
    return []


print(find_redundant_connection([[1, 2], [1, 3], [2, 3]]))
print(find_redundant_connection([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]]))
''', js=DSU_JS + r'''
function findRedundantConnection(edges) {
  const d = new DSU(edges.length + 1);
  for (const [a, b] of edges) if (!d.union(a, b)) return [a, b];   // already connected: the cycle edge
  return [];
}

console.log(`[${findRedundantConnection([[1, 2], [1, 3], [2, 3]]).join(", ")}]`);
console.log(`[${findRedundantConnection([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]]).join(", ")}]`);
''', java=r'''
import java.util.*;

public class RedundantConnection {
''' + DSU_JAVA + r'''
    static int[] findRedundantConnection(int[][] edges) {
        DSU d = new DSU(edges.length + 1);
        for (int[] e : edges) if (!d.union(e[0], e[1])) return e;   // already connected: the cycle edge
        return new int[0];
    }

    public static void main(String[] args) {
        System.out.println(Arrays.toString(findRedundantConnection(new int[][]{{1, 2}, {1, 3}, {2, 3}})));
        System.out.println(Arrays.toString(findRedundantConnection(new int[][]{{1, 2}, {2, 3}, {3, 4}, {1, 4}, {1, 5}})));
    }
}
''', ts=DSU_TS + r'''
function findRedundantConnection(edges: number[][]): number[] {
  const d = new DSU(edges.length + 1);
  for (const [a, b] of edges) if (!d.union(a, b)) return [a, b];   // already connected: the cycle edge
  return [];
}

console.log(`[${findRedundantConnection([[1, 2], [1, 3], [2, 3]]).join(", ")}]`);
console.log(`[${findRedundantConnection([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]]).join(", ")}]`);
''')

t.code('p_equations', py=DSU_PY + r'''

def equations_possible(equations):
    d = DSU(26)
    for e in equations:                         # first glue together everything that must be equal
        if e[1] == "=":
            d.union(ord(e[0]) - 97, ord(e[3]) - 97)
    for e in equations:                         # then no "not equal" may join two glued letters
        if e[1] == "!" and d.find(ord(e[0]) - 97) == d.find(ord(e[3]) - 97):
            return False
    return True


for eqs in (["a==b", "b!=a"], ["b==a", "a==b"], ["a==b", "b==c", "a!=c"], ["c==c", "b==d", "x!=z"]):
    print(eqs, "->", str(equations_possible(eqs)).lower())
''', js=DSU_JS + r'''
function equationsPossible(equations) {
  const d = new DSU(26), id = ch => ch.charCodeAt(0) - 97;
  for (const e of equations) if (e[1] === "=") d.union(id(e[0]), id(e[3]));   // glue equal letters first
  for (const e of equations) if (e[1] === "!" && d.find(id(e[0])) === d.find(id(e[3]))) return false;
  return true;
}

for (const eqs of [["a==b", "b!=a"], ["b==a", "a==b"], ["a==b", "b==c", "a!=c"], ["c==c", "b==d", "x!=z"]])
  console.log(`[${eqs.map(e => `'${e}'`).join(", ")}] -> ${equationsPossible(eqs)}`);
''', java=r'''
import java.util.*;

public class EqualityEquations {
''' + DSU_JAVA + r'''
    static boolean equationsPossible(String[] equations) {
        DSU d = new DSU(26);
        for (String e : equations) if (e.charAt(1) == '=') d.union(e.charAt(0) - 'a', e.charAt(3) - 'a');   // glue first
        for (String e : equations)
            if (e.charAt(1) == '!' && d.find(e.charAt(0) - 'a') == d.find(e.charAt(3) - 'a')) return false;
        return true;
    }

    public static void main(String[] args) {
        String[][] all = {{"a==b", "b!=a"}, {"b==a", "a==b"}, {"a==b", "b==c", "a!=c"}, {"c==c", "b==d", "x!=z"}};
        for (String[] eqs : all) {
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < eqs.length; i++) sb.append(i > 0 ? ", " : "").append("'").append(eqs[i]).append("'");
            System.out.println(sb + "] -> " + equationsPossible(eqs));
        }
    }
}
''', ts=DSU_TS + r'''
function equationsPossible(equations: string[]): boolean {
  const d = new DSU(26), id = (ch: string): number => ch.charCodeAt(0) - 97;
  for (const e of equations) if (e[1] === "=") d.union(id(e[0]), id(e[3]));   // glue equal letters first
  for (const e of equations) if (e[1] === "!" && d.find(id(e[0])) === d.find(id(e[3]))) return false;
  return true;
}

for (const eqs of [["a==b", "b!=a"], ["b==a", "a==b"], ["a==b", "b==c", "a!=c"], ["c==c", "b==d", "x!=z"]])
  console.log(`[${eqs.map(e => `'${e}'`).join(", ")}] -> ${equationsPossible(eqs)}`);
''')

t.code('p_network', py=DSU_PY + r'''

def make_connected(n, connections):
    if len(connections) < n - 1:
        return -1                               # not enough cables to link n computers at all
    d, groups = DSU(n), n
    for a, b in connections:
        if d.union(a, b):
            groups -= 1
    return groups - 1                           # one spare cable per extra group


print(make_connected(4, [[0, 1], [0, 2], [1, 2]]))
print(make_connected(6, [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3]]))
print(make_connected(6, [[0, 1], [0, 2], [0, 3], [1, 2]]))
''', js=DSU_JS + r'''
function makeConnected(n, connections) {
  if (connections.length < n - 1) return -1;     // not enough cables to link n computers at all
  const d = new DSU(n);
  let groups = n;
  for (const [a, b] of connections) if (d.union(a, b)) groups--;
  return groups - 1;                             // one spare cable per extra group
}

console.log(makeConnected(4, [[0, 1], [0, 2], [1, 2]]));
console.log(makeConnected(6, [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3]]));
console.log(makeConnected(6, [[0, 1], [0, 2], [0, 3], [1, 2]]));
''', java=r'''
public class NetworkConnected {
''' + DSU_JAVA + r'''
    static int makeConnected(int n, int[][] connections) {
        if (connections.length < n - 1) return -1;        // not enough cables to link n computers
        DSU d = new DSU(n);
        int groups = n;
        for (int[] c : connections) if (d.union(c[0], c[1])) groups--;
        return groups - 1;                                // one spare cable per extra group
    }

    public static void main(String[] args) {
        System.out.println(makeConnected(4, new int[][]{{0, 1}, {0, 2}, {1, 2}}));
        System.out.println(makeConnected(6, new int[][]{{0, 1}, {0, 2}, {0, 3}, {1, 2}, {1, 3}}));
        System.out.println(makeConnected(6, new int[][]{{0, 1}, {0, 2}, {0, 3}, {1, 2}}));
    }
}
''', ts=DSU_TS + r'''
function makeConnected(n: number, connections: number[][]): number {
  if (connections.length < n - 1) return -1;     // not enough cables to link n computers at all
  const d = new DSU(n);
  let groups = n;
  for (const [a, b] of connections) if (d.union(a, b)) groups--;
  return groups - 1;                             // one spare cable per extra group
}

console.log(makeConnected(4, [[0, 1], [0, 2], [1, 2]]));
console.log(makeConnected(6, [[0, 1], [0, 2], [0, 3], [1, 2], [1, 3]]));
console.log(makeConnected(6, [[0, 1], [0, 2], [0, 3], [1, 2]]));
''')

t.code('p_accounts', py=DSU_PY + r'''

def accounts_merge(accounts):
    owner, idx = {}, {}
    for a in accounts:                          # give every email a number
        for e in a[1:]:
            if e not in idx:
                idx[e] = len(idx)
            owner[e] = a[0]
    d = DSU(len(idx))
    for a in accounts:                          # emails on one account belong together
        for e in a[2:]:
            d.union(idx[a[1]], idx[e])
    groups = {}
    for e, i in idx.items():
        groups.setdefault(d.find(i), []).append(e)
    return sorted([owner[g[0]]] + sorted(g) for g in groups.values())


for row in accounts_merge([["John", "johnsmith@mail.com", "john_newyork@mail.com"],
                           ["John", "johnsmith@mail.com", "john00@mail.com"],
                           ["Mary", "mary@mail.com"],
                           ["John", "johnnybravo@mail.com"]]):
    print(row)
''', js=DSU_JS + r'''
function accountsMerge(accounts) {
  const owner = new Map(), idx = new Map();
  for (const a of accounts) for (const e of a.slice(1)) {   // give every email a number
    if (!idx.has(e)) idx.set(e, idx.size);
    owner.set(e, a[0]);
  }
  const d = new DSU(idx.size);
  for (const a of accounts) for (const e of a.slice(2)) d.union(idx.get(a[1]), idx.get(e));   // same account
  const groups = new Map();
  for (const [e, i] of idx) {
    const r = d.find(i);
    if (!groups.has(r)) groups.set(r, []);
    groups.get(r).push(e);
  }
  const rows = [...groups.values()].map(g => [owner.get(g[0]), ...g.sort()]);
  return rows.sort((p, q) => (p.join("\u0000") < q.join("\u0000") ? -1 : 1));
}

for (const row of accountsMerge([["John", "johnsmith@mail.com", "john_newyork@mail.com"],
                                 ["John", "johnsmith@mail.com", "john00@mail.com"],
                                 ["Mary", "mary@mail.com"],
                                 ["John", "johnnybravo@mail.com"]]))
  console.log(`[${row.map(x => `'${x}'`).join(", ")}]`);
''', java=r'''
import java.util.*;

public class AccountsMerge {
''' + DSU_JAVA + r'''
    static List<List<String>> accountsMerge(List<List<String>> accounts) {
        Map<String, String> owner = new HashMap<>();
        Map<String, Integer> idx = new LinkedHashMap<>();
        for (List<String> a : accounts)                     // give every email a number
            for (String e : a.subList(1, a.size())) { idx.putIfAbsent(e, idx.size()); owner.put(e, a.get(0)); }
        DSU d = new DSU(idx.size());
        for (List<String> a : accounts)                     // emails on one account belong together
            for (String e : a.subList(2, a.size())) d.union(idx.get(a.get(1)), idx.get(e));
        Map<Integer, List<String>> groups = new HashMap<>();
        for (Map.Entry<String, Integer> en : idx.entrySet())
            groups.computeIfAbsent(d.find(en.getValue()), k -> new ArrayList<>()).add(en.getKey());
        List<List<String>> rows = new ArrayList<>();
        for (List<String> g : groups.values()) {
            Collections.sort(g);
            List<String> row = new ArrayList<>();
            row.add(owner.get(g.get(0)));
            row.addAll(g);
            rows.add(row);
        }
        rows.sort((p, q) -> String.join("\u0000", p).compareTo(String.join("\u0000", q)));
        return rows;
    }

    public static void main(String[] args) {
        List<List<String>> in = List.of(
            List.of("John", "johnsmith@mail.com", "john_newyork@mail.com"),
            List.of("John", "johnsmith@mail.com", "john00@mail.com"),
            List.of("Mary", "mary@mail.com"),
            List.of("John", "johnnybravo@mail.com"));
        for (List<String> row : accountsMerge(in)) {
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < row.size(); i++) sb.append(i > 0 ? ", " : "").append("'").append(row.get(i)).append("'");
            System.out.println(sb + "]");
        }
    }
}
''', ts=DSU_TS + r'''
function accountsMerge(accounts: string[][]): string[][] {
  const owner = new Map<string, string>(), idx = new Map<string, number>();
  for (const a of accounts) for (const e of a.slice(1)) {   // give every email a number
    if (!idx.has(e)) idx.set(e, idx.size);
    owner.set(e, a[0]);
  }
  const d = new DSU(idx.size);
  for (const a of accounts) for (const e of a.slice(2)) d.union(idx.get(a[1])!, idx.get(e)!);   // same account
  const groups = new Map<number, string[]>();
  for (const [e, i] of idx) {
    const r = d.find(i);
    if (!groups.has(r)) groups.set(r, []);
    groups.get(r)!.push(e);
  }
  const rows = [...groups.values()].map(g => [owner.get(g[0])!, ...g.sort()]);
  return rows.sort((p, q) => (p.join("\u0000") < q.join("\u0000") ? -1 : 1));
}

for (const row of accountsMerge([["John", "johnsmith@mail.com", "john_newyork@mail.com"],
                                 ["John", "johnsmith@mail.com", "john00@mail.com"],
                                 ["Mary", "mary@mail.com"],
                                 ["John", "johnnybravo@mail.com"]]))
  console.log(`[${row.map(x => `'${x}'`).join(", ")}]`);
''')

t.code('p_division', py=r'''
def calc_equation(equations, values, queries):
    parent, weight = {}, {}                     # weight[x] = x divided by parent[x]

    def find(x):
        if parent[x] != x:
            p = parent[x]
            root = find(p)
            weight[x] *= weight[p]
            parent[x] = root
        return parent[x]

    for (a, b), v in zip(equations, values):
        for x in (a, b):
            if x not in parent:
                parent[x], weight[x] = x, 1.0
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            weight[ra] = v * weight[b] / weight[a]
    out = []
    for a, b in queries:
        if a not in parent or b not in parent or find(a) != find(b):
            out.append(-1.0)
        else:
            out.append(weight[a] / weight[b])
    return out


res = calc_equation([["a", "b"], ["b", "c"]], [2.0, 3.0],
                    [["a", "c"], ["b", "a"], ["a", "e"], ["a", "a"], ["x", "x"]])
print("[" + ", ".join(f"{v:.5f}" for v in res) + "]")
''', js=r'''
function calcEquation(equations, values, queries) {
  const parent = new Map(), weight = new Map();  // weight(x) = x divided by parent(x)
  const find = x => {
    if (parent.get(x) !== x) {
      const p = parent.get(x), root = find(p);
      weight.set(x, weight.get(x) * weight.get(p));
      parent.set(x, root);
    }
    return parent.get(x);
  };
  equations.forEach(([a, b], i) => {
    for (const x of [a, b]) if (!parent.has(x)) { parent.set(x, x); weight.set(x, 1); }
    const ra = find(a), rb = find(b);
    if (ra !== rb) { parent.set(ra, rb); weight.set(ra, values[i] * weight.get(b) / weight.get(a)); }
  });
  return queries.map(([a, b]) => (!parent.has(a) || !parent.has(b) || find(a) !== find(b) ? -1 : weight.get(a) / weight.get(b)));
}

const res = calcEquation([["a", "b"], ["b", "c"]], [2, 3], [["a", "c"], ["b", "a"], ["a", "e"], ["a", "a"], ["x", "x"]]);
console.log(`[${res.map(v => v.toFixed(5)).join(", ")}]`);
''', java=r'''
import java.util.*;

public class EvaluateDivision {
    static Map<String, String> parent = new HashMap<>();
    static Map<String, Double> weight = new HashMap<>();   // weight(x) = x divided by parent(x)

    static String find(String x) {
        if (!parent.get(x).equals(x)) {
            String p = parent.get(x), root = find(p);
            weight.put(x, weight.get(x) * weight.get(p));
            parent.put(x, root);
        }
        return parent.get(x);
    }

    static double[] calcEquation(String[][] equations, double[] values, String[][] queries) {
        for (int i = 0; i < equations.length; i++) {
            String a = equations[i][0], b = equations[i][1];
            for (String x : new String[]{a, b}) if (!parent.containsKey(x)) { parent.put(x, x); weight.put(x, 1.0); }
            String ra = find(a), rb = find(b);
            if (!ra.equals(rb)) { parent.put(ra, rb); weight.put(ra, values[i] * weight.get(b) / weight.get(a)); }
        }
        double[] out = new double[queries.length];
        for (int i = 0; i < queries.length; i++) {
            String a = queries[i][0], b = queries[i][1];
            out[i] = !parent.containsKey(a) || !parent.containsKey(b) || !find(a).equals(find(b)) ? -1.0 : weight.get(a) / weight.get(b);
        }
        return out;
    }

    public static void main(String[] args) {
        double[] res = calcEquation(new String[][]{{"a", "b"}, {"b", "c"}}, new double[]{2.0, 3.0},
                new String[][]{{"a", "c"}, {"b", "a"}, {"a", "e"}, {"a", "a"}, {"x", "x"}});
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < res.length; i++) sb.append(i > 0 ? ", " : "").append(String.format("%.5f", res[i]));
        System.out.println(sb + "]");
    }
}
''', ts=r'''
function calcEquation(equations: string[][], values: number[], queries: string[][]): number[] {
  const parent = new Map<string, string>(), weight = new Map<string, number>();   // x divided by parent(x)
  const find = (x: string): string => {
    if (parent.get(x) !== x) {
      const p = parent.get(x)!, root = find(p);
      weight.set(x, weight.get(x)! * weight.get(p)!);
      parent.set(x, root);
    }
    return parent.get(x)!;
  };
  equations.forEach(([a, b], i) => {
    for (const x of [a, b]) if (!parent.has(x)) { parent.set(x, x); weight.set(x, 1); }
    const ra = find(a), rb = find(b);
    if (ra !== rb) { parent.set(ra, rb); weight.set(ra, values[i] * weight.get(b)! / weight.get(a)!); }
  });
  return queries.map(([a, b]) => (!parent.has(a) || !parent.has(b) || find(a) !== find(b) ? -1 : weight.get(a)! / weight.get(b)!));
}

const res = calcEquation([["a", "b"], ["b", "c"]], [2, 3], [["a", "c"], ["b", "a"], ["a", "e"], ["a", "a"], ["x", "x"]]);
console.log(`[${res.map(v => v.toFixed(5)).join(", ")}]`);
''')

t.code('p_limited', py=DSU_PY + r'''

def distance_limited_paths_exist(n, edge_list, queries):
    edge_list = sorted(edge_list, key=lambda e: e[2])
    order = sorted(range(len(queries)), key=lambda i: queries[i][2])   # small limits first
    d, ans, k = DSU(n), [False] * len(queries), 0
    for i in order:
        p, q, limit = queries[i]
        while k < len(edge_list) and edge_list[k][2] < limit:   # add every edge strictly below the limit
            d.union(edge_list[k][0], edge_list[k][1])
            k += 1
        ans[i] = d.find(p) == d.find(q)
    return ans


print(str(distance_limited_paths_exist(3, [[0, 1, 2], [1, 2, 4], [2, 0, 8], [1, 0, 16]], [[0, 1, 2], [0, 2, 5]])).lower())
print(str(distance_limited_paths_exist(5, [[0, 1, 10], [1, 2, 5], [2, 3, 9], [3, 4, 13]], [[0, 4, 14], [1, 4, 13]])).lower())
''', js=DSU_JS + r'''
function distanceLimitedPathsExist(n, edgeList, queries) {
  const edges = [...edgeList].sort((a, b) => a[2] - b[2]);
  const order = queries.map((_, i) => i).sort((i, j) => queries[i][2] - queries[j][2]);   // small limits first
  const d = new DSU(n), ans = new Array(queries.length).fill(false);
  let k = 0;
  for (const i of order) {
    const [p, q, limit] = queries[i];
    while (k < edges.length && edges[k][2] < limit) { d.union(edges[k][0], edges[k][1]); k++; }   // below limit
    ans[i] = d.find(p) === d.find(q);
  }
  return ans;
}

console.log(`[${distanceLimitedPathsExist(3, [[0, 1, 2], [1, 2, 4], [2, 0, 8], [1, 0, 16]], [[0, 1, 2], [0, 2, 5]]).join(", ")}]`);
console.log(`[${distanceLimitedPathsExist(5, [[0, 1, 10], [1, 2, 5], [2, 3, 9], [3, 4, 13]], [[0, 4, 14], [1, 4, 13]]).join(", ")}]`);
''', java=r'''
import java.util.*;

public class LimitedPaths {
''' + DSU_JAVA + r'''
    static boolean[] distanceLimitedPathsExist(int n, int[][] edgeList, int[][] queries) {
        Arrays.sort(edgeList, (a, b) -> a[2] - b[2]);
        Integer[] order = new Integer[queries.length];
        for (int i = 0; i < order.length; i++) order[i] = i;
        Arrays.sort(order, (i, j) -> queries[i][2] - queries[j][2]);   // small limits first
        DSU d = new DSU(n);
        boolean[] ans = new boolean[queries.length];
        int k = 0;
        for (int i : order) {
            while (k < edgeList.length && edgeList[k][2] < queries[i][2]) { d.union(edgeList[k][0], edgeList[k][1]); k++; }
            ans[i] = d.find(queries[i][0]) == d.find(queries[i][1]);
        }
        return ans;
    }

    public static void main(String[] args) {
        System.out.println(Arrays.toString(distanceLimitedPathsExist(3, new int[][]{{0, 1, 2}, {1, 2, 4}, {2, 0, 8}, {1, 0, 16}}, new int[][]{{0, 1, 2}, {0, 2, 5}})));
        System.out.println(Arrays.toString(distanceLimitedPathsExist(5, new int[][]{{0, 1, 10}, {1, 2, 5}, {2, 3, 9}, {3, 4, 13}}, new int[][]{{0, 4, 14}, {1, 4, 13}})));
    }
}
''', ts=DSU_TS + r'''
function distanceLimitedPathsExist(n: number, edgeList: number[][], queries: number[][]): boolean[] {
  const edges = [...edgeList].sort((a, b) => a[2] - b[2]);
  const order = queries.map((_, i) => i).sort((i, j) => queries[i][2] - queries[j][2]);   // small limits first
  const d = new DSU(n), ans: boolean[] = new Array(queries.length).fill(false);
  let k = 0;
  for (const i of order) {
    const [p, q, limit] = queries[i];
    while (k < edges.length && edges[k][2] < limit) { d.union(edges[k][0], edges[k][1]); k++; }   // below limit
    ans[i] = d.find(p) === d.find(q);
  }
  return ans;
}

console.log(`[${distanceLimitedPathsExist(3, [[0, 1, 2], [1, 2, 4], [2, 0, 8], [1, 0, 16]], [[0, 1, 2], [0, 2, 5]]).join(", ")}]`);
console.log(`[${distanceLimitedPathsExist(5, [[0, 1, 10], [1, 2, 5], [2, 3, 9], [3, 4, 13]], [[0, 4, 14], [1, 4, 13]]).join(", ")}]`);
''')

# ---------------------------------------------------------------- practice
t.leet(1971, 'e', 'p_path', title='Find if Path Exists in Graph', url='https://leetcode.com/problems/find-if-path-exists-in-graph/', diff='Easy',
       statement='<p>A graph has n points and a list of two way edges. Return true if you can travel from source to destination.</p>',
       example='n = 3, edges = [[0,1],[1,2],[2,0]], 0 to 2  →  true\nn = 6, edges = [[0,1],[0,2],[3,5],[5,4],[4,3]], 0 to 5  →  false',
       hint='Two points are connected exactly when they end up with the same leader.',
       approach='<p>Union the two ends of every edge. Then compare find(source) with find(destination). Breadth first search works too, but union find needs no adjacency lists and handles edges arriving one at a time.</p>',
       time='O((n + e) × α(n))', space='O(n)')
t.leet(547, 'e', 'p_provinces', title='Number of Provinces', url='https://leetcode.com/problems/number-of-provinces/', diff='Medium',
       statement='<p>isConnected[i][j] = 1 means cities i and j are directly linked. A province is a group of cities linked directly or through others. Return the number of provinces.</p>',
       example='[[1,1,0],[1,1,0],[0,0,1]]  →  2\n[[1,0,0],[0,1,0],[0,0,1]]  →  3',
       hint='Start with n groups and subtract one for every union that really joins two groups.',
       approach='<p>Walk the upper half of the matrix. For each 1, union the two cities. union returns true only when two different groups merge, so count down from n each time it does. What is left is the number of provinces.</p>',
       time='O(n² × α(n))', space='O(n)')
t.leet(684, 'm', 'p_redundant', title='Redundant Connection', url='https://leetcode.com/problems/redundant-connection/', diff='Medium',
       statement='<p>A tree with n nodes got one extra edge, which made a cycle. Return the edge that can be removed so the rest is a tree. If several could go, return the one that appears last.</p>',
       example='[[1,2],[1,3],[2,3]]              →  [2, 3]\n[[1,2],[2,3],[3,4],[1,4],[1,5]]  →  [1, 4]',
       hint='Add edges in order. The first edge whose two ends are already connected closes the cycle.',
       approach='<p>Process the edges in the given order with union find. When union finds both ends already in one group, that edge closes the cycle. Because the list holds exactly one extra edge, this first such edge is also the last edge in the cycle, which is the one the problem wants.</p>',
       time='O(n × α(n))', space='O(n)')
t.leet(990, 'm', 'p_equations', title='Satisfiability of Equality Equations', url='https://leetcode.com/problems/satisfiability-of-equality-equations/', diff='Medium',
       statement='<p>Each equation looks like "a==b" or "a!=b" with single letter variables. Return true if you can give every letter a number so that all equations hold.</p>',
       example='["a==b", "b!=a"]          →  false\n["b==a", "a==b"]          →  true\n["a==b", "b==c", "a!=c"]  →  false',
       hint='Handle every "==" first. Then check the "!=" ones.',
       approach='<p>Equality is catching: a==b and b==c force a==c. So first union the letters of every "==". Only then look at each "!=". If its two letters share a leader, they are forced to be equal, and the equations cannot all hold. Doing the two passes in this order is the key step.</p>',
       time='O(n × α(26))', space='O(26)')
t.leet(721, 'h', 'p_accounts', title='Accounts Merge', url='https://leetcode.com/problems/accounts-merge/', diff='Medium',
       statement='<p>Each account is a name followed by emails. Two accounts belong to the same person if they share any email. Merge them, and return each person as the name followed by their emails in sorted order.</p>',
       example='[John, js@, jny@], [John, js@, j00@], [Mary, m@], [John, jb@]\n→  [John, j00@, jny@, js@], [John, jb@], [Mary, m@]',
       hint='Give every email a number, and union all emails that sit on the same account.',
       approach='<p>Number each distinct email and remember its owner name. For every account, union its first email with each of the others. Then group emails by their leader, sort each group and put the owner name in front. Two people can share a name, which is why emails, not names, decide the groups.</p>',
       time='O(E log E), E = number of emails', space='O(E)')
t.leet(1319, 'h', 'p_network', title='Number of Operations to Make Network Connected', url='https://leetcode.com/problems/number-of-operations-to-make-network-connected/', diff='Medium',
       statement='<p>n computers are linked by cables. In one move you can unplug a cable and plug it between two other computers. Return the fewest moves to connect every computer, or −1 if it cannot be done.</p>',
       example='n = 4, [[0,1],[0,2],[1,2]]              →  1\nn = 6, [[0,1],[0,2],[0,3],[1,2],[1,3]]  →  2\nn = 6, [[0,1],[0,2],[0,3],[1,2]]        →  −1',
       hint='n computers need at least n − 1 cables. If there are enough, count the groups.',
       approach='<p>With fewer than n − 1 cables it is impossible. Otherwise there are always enough spare cables, because every cable that closes a cycle is spare. Count the groups with union find. Joining g groups needs exactly g − 1 moves.</p>',
       time='O((n + c) × α(n))', space='O(n)')
t.leet(399, 'x', 'p_division', title='Evaluate Division', url='https://leetcode.com/problems/evaluate-division/', diff='Medium',
       statement='<p>You know some equations like a ÷ b = 2.0. Answer queries like a ÷ c, or return −1.0 when the answer cannot be worked out.</p>',
       example='a ÷ b = 2, b ÷ c = 3\na ÷ c → 6.0, b ÷ a → 0.5, a ÷ e → −1.0, a ÷ a → 1.0, x ÷ x → −1.0',
       hint='Store, for every variable, its ratio to its leader.',
       approach='<p>This is the weighted union find from the lesson. weight[x] is x divided by its parent, and find multiplies weights while it compresses the path, so afterwards weight[x] is x divided by the root. To join a ÷ b = v, hang a\'s root under b\'s root with weight v × weight[b] ÷ weight[a]. A query in one group is weight[a] ÷ weight[b]. Unknown variables give −1.</p>',
       time='O((e + q) × α(n))', space='O(n)')
t.leet(1697, 'x', 'p_limited', title='Checking Existence of Edge Length Limited Paths', url='https://leetcode.com/problems/checking-existence-of-edge-length-limited-paths/', diff='Hard',
       statement='<p>For each query [p, q, limit], decide whether there is a path from p to q that uses only edges strictly shorter than limit.</p>',
       example='n = 3, edges [[0,1,2],[1,2,4],[2,0,8],[1,0,16]], queries [[0,1,2],[0,2,5]]  →  [false, true]',
       hint='Sort the queries by limit and add edges to union find as the limit grows.',
       approach='<p>Sort edges by length and queries by limit. Walk the queries from the smallest limit. Before answering, union every edge shorter than the limit, then compare leaders. Each edge is added once in total. This is the offline trick from the lesson, and it turns a graph search per query into a single sweep.</p>',
       time='O(e log e + q log q)', space='O(n + q)')

# ---------------------------------------------------------------- lessons
PARTS = [
    dict(id='leaders', emoji='🤝', title='Union find: who belongs with whom', html='''
<p>Imagine a class where friends form groups, and a friend of a friend is in your group too. <b>Union find</b>, also called disjoint set union, answers two questions fast. <b>find(x)</b> returns the leader of x\'s group. <b>union(a, b)</b> joins the groups of a and b. Every item keeps one pointer to its parent, and a leader points to itself. To find a leader, climb the pointers until one points to itself.</p>
<div class="viz" data-viz="pk" data-pk="ufbasic"></div>
<div class="c3" data-k="basic" data-label="Parent pointers, find and union"></div>
<div class="tip">Two items are in the same group exactly when they have the same leader. That one comparison replaces a whole graph search.</div>
'''),
    dict(id='size-compress', emoji='⚡', title='Union by size and path compression', html='''
<p>The simple version can build a long chain, and then find climbs the whole chain. Two small rules fix it. <b>Union by size</b> always hangs the smaller tree under the bigger one, so trees stay short. <b>Path compression</b> makes every item on a find path point straight at the leader, so the next find takes one step.</p>
<div class="viz" data-viz="pk" data-pk="ufcompress"></div>
<div class="c3" data-k="fast" data-label="Naive versus union by size plus path compression"></div>
<div class="tw"><table class="jt"><tr><th>Version</th><th>Cost per operation</th></tr>
<tr><td>Plain parent pointers</td><td>O(n) in the worst case</td></tr>
<tr><td>Union by size only</td><td>O(log n)</td></tr>
<tr><td>Size plus path compression</td><td>O(α(n)), at most 4 for any real n</td></tr></table></div>
<span class="eq">α(n) is the inverse Ackermann function: α(n) ≤ 4 for every n up to about 2<sup>2<sup>65536</sup></sup></span>
<div class="exam">Robert Tarjan proved the α(n) bound in 1975. Path halving, which points each node at its grandparent while climbing, gives the same bound with a simpler loop.</div>
'''),
    dict(id='cycles', emoji='🔁', title='Counting groups and catching cycles', html='''
<p>Start with n groups, one per item. Each successful union joins two groups into one, so the group count drops by 1. When a union finds both ends <b>already sharing a leader</b>, the new edge connects two items that were already linked. In a graph, that edge closes a cycle.</p>
<div class="viz" data-viz="pk" data-pk="ufcycle"></div>
<div class="c3" data-k="cycles" data-label="Groups left and cycle edges"></div>
<div class="tip">This is exactly how Kruskal\'s algorithm builds a minimum spanning tree in the Graphs chapter: take edges from cheapest up, and skip every edge that would close a cycle.</div>
'''),
    dict(id='weighted', emoji='⚖️', title='Weighted union find: ratios and differences', html='''
<p>Sometimes the groups carry numbers. If a cake costs as much as 4 buns, and a bun as much as 2.5 candies, then a cake costs 10 candies. A <b>weighted union find</b> stores, next to every parent pointer, the ratio between an item and its parent. Multiply the ratios along the path and you get the ratio to the leader. Two items in the same group can then be compared directly.</p>
<div class="viz" data-viz="pk" data-pk="ufweight"></div>
<div class="c3" data-k="weighted" data-label="Price ratios through a weighted union find"></div>
<span class="eq">weight(x) = x ÷ root &nbsp;&nbsp; so &nbsp; a ÷ b = weight(a) ÷ weight(b)</span>
<div class="tip">With differences instead of ratios, the same idea checks things like "Ann is 3 years older than Bob" for contradictions. Add along the path instead of multiplying.</div>
'''),
    dict(id='offline', emoji='🚚', title='Offline queries: answer in a clever order', html='''
<p>Union find can join groups but it cannot split them. Some problems seem to need splitting, such as "which towns can a tall truck reach, if it may only use roads whose height limit is below its height?" The trick is to answer the questions in a smart order instead of the given one. Sort the trucks from short to tall. As the trucks get taller, more roads <b>open</b> and nothing ever closes, so union find only ever adds.</p>
<div class="viz" data-viz="pk" data-pk="ufoffline"></div>
<div class="c3" data-k="offline" data-label="Trucks answered from short to tall"></div>
<div class="warn">This only works when all the questions are known in advance. If each answer must be given before the next question arrives, you need other tools, such as union find with rollback or a link cut tree.</div>
'''),
    dict(id='islands', emoji='🏝️', title='Islands appearing on a grid', html='''
<p>Picture a map where land appears one square at a time, like a volcano building new islands. After each new square, how many islands are there? Every new square starts as its own island, so add 1. Then check its four neighbours. Every neighbour that is land and in a <b>different</b> island merges with it, so subtract 1 for each merge. Union find handles each new square in almost constant time.</p>
<div class="viz" data-viz="pk" data-pk="ufgrid"></div>
<div class="c3" data-k="islands" data-label="Island count after each new square of land"></div>
<div class="tip">A cell at row r and column c becomes the single number r × columns + c, so a grid needs no special union find, only that numbering.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay. They share one small union find class with union by size and path halving.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Idea</th></tr>
<tr><td><a href="#lc1971">1971. Find if Path Exists in Graph</a></td><td>Easy</td><td>same leader</td></tr>
<tr><td><a href="#lc547">547. Number of Provinces</a></td><td>Easy</td><td>count the groups</td></tr>
<tr><td><a href="#lc684">684. Redundant Connection</a></td><td>Medium</td><td>the edge that closes a cycle</td></tr>
<tr><td><a href="#lc990">990. Satisfiability of Equality Equations</a></td><td>Medium</td><td>equal first, then not equal</td></tr>
<tr><td><a href="#lc721">721. Accounts Merge</a></td><td>Hard</td><td>join by shared email</td></tr>
<tr><td><a href="#lc1319">1319. Number of Operations to Make Network Connected</a></td><td>Hard</td><td>groups minus one</td></tr>
<tr><td><a href="#lc399">399. Evaluate Division</a></td><td>Expert</td><td>weighted union find</td></tr>
<tr><td><a href="#lc1697">1697. Checking Existence of Edge Length Limited Paths</a></td><td>Expert</td><td>offline queries</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const pick = a => a[Math.floor(Math.random() * a.length)];
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));

  /* draw a forest from parent pointers: leaders on top, children below, arrows point at the parent */
  const forest = (parent, label, ncls = {}, ecls = {}, w0 = 440) => {
    const n = parent.length, kids = parent.map(() => []), roots = [];
    parent.forEach((p, i) => { if (p === i) roots.push(i); else kids[p].push(i); });
    const pos = {};
    let leaf = 0, maxd = 0;
    const walk = (v, d) => { maxd = Math.max(maxd, d); if (!kids[v].length) { pos[v] = [leaf++, d]; return; } kids[v].forEach(k => walk(k, d + 1)); const xs = kids[v].map(k => pos[k][0]); pos[v] = [(xs[0] + xs[xs.length - 1]) / 2, d]; };
    roots.forEach(r => walk(r, 0));
    const w = Math.max(w0, leaf * 44 + 20), h = 44 + maxd * 52;
    const nodes = Object.entries(pos).map(([v, [x, d]]) => [Number(v), Math.round(leaf > 1 ? 22 + x * (w - 44) / (leaf - 1) : w / 2), 22 + d * 52, v]);
    const edges = [];
    parent.forEach((p, i) => { if (p !== i) edges.push([i, p]); });
    return { t: 'graph', label, w, h, nodes, edges, dir: true, ncls: Object.assign(Object.fromEntries(roots.map(r => [r, 'sel'])), ncls), ecls };
  };
  const findPath = (parent, x) => { const p = [x]; while (parent[x] !== x) { x = parent[x]; p.push(x); } return p; };

  /* ---------- basics ---------- */
  D.ufbasic = el => PK.widget(el, {
    title: 'Join friend groups with parent pointers', sub: 'Blue nodes are leaders, and an arrow points from a friend to their parent. find climbs the arrows, union points one leader at the other.',
    inputs: [{ k: 'u', label: 'Unions (a-b)', type: 'text', val: '1-2, 3-4, 2-4, 6-7', w: 200 }, { k: 'q', label: 'Ask about', type: 'text', val: '1 3', w: 70 }],
    random: () => { const u = []; for (let i = 0; i < rnd(3, 6); i++) { const a = rnd(0, 7); let b = rnd(0, 7); if (b === a) b = (a + 1) % 8; u.push(a + '-' + b); } return { u: u.join(', '), q: rnd(0, 7) + ' ' + rnd(0, 7) }; },
    check: v => { const ps = String(v.u).split(','); const ok = ps.length <= 7 && ps.every(p => /^\s*[0-7]\s*-\s*[0-7]\s*$/.test(p)); return ok && /^\s*[0-7]\s+[0-7]\s*$/.test(v.q) ? '' : 'Write up to 7 pairs like 1-2 using 0 to 7, and two numbers to ask about.'; },
    frames: ({ u, q }) => {
      const pairs = String(u).split(',').map(p => p.split('-').map(Number)), parent = Array.from({ length: 8 }, (_, i) => i), F = [];
      const pic = (nc = {}, ec = {}) => [forest(parent, 'Groups as trees', nc, ec), { t: 'row', label: 'parent array', cells: parent.slice() }];
      F.push({ mood: 'think', msg: 'Eight people, each in their own group, so each is their own leader.', vars: { groups: 8 }, layers: pic() });
      for (const [a, b] of pairs) {
        const pa = findPath(parent, a), pb = findPath(parent, b), ra = pa[pa.length - 1], rb = pb[pb.length - 1];
        const hl = Object.fromEntries(pa.concat(pb).map(x => [x, 'look']));
        F.push({ mood: 'look', msg: `union(${a}, ${b}): climb from ${a} to leader ${ra}, and from ${b} to leader ${rb}.`, vars: { groups: parent.filter((p, i) => p === i).length }, layers: pic(hl) });
        if (ra === rb) { F.push({ mood: 'sad', msg: `Same leader ${ra}. They are already friends, nothing changes.`, vars: { groups: parent.filter((p, i) => p === i).length }, layers: pic({ [ra]: 'no' }) }); continue; }
        parent[rb] = ra;
        F.push({ mood: 'happy', msg: `Point leader ${rb} at leader ${ra}. Two groups became one.`, vars: { groups: parent.filter((p, i) => p === i).length }, layers: pic({ [rb]: 'yes', [ra]: 'yes' }, { [rb + '-' + ra]: 'yes' }) });
      }
      const [x, y] = String(q).trim().split(/\s+/).map(Number), px = findPath(parent, x), py = findPath(parent, y), same = px[px.length - 1] === py[py.length - 1];
      F.push({ mood: same ? 'wow' : 'sad', fx: same ? 'rain' : 'shake', msg: `find(${x}) = ${px[px.length - 1]} and find(${y}) = ${py[py.length - 1]}. ${same ? `Same leader, so <b>${x} and ${y} are in one group</b>.` : `Different leaders, so ${x} and ${y} are <b>not</b> in one group.`}`, vars: { groups: parent.filter((p, i) => p === i).length }, layers: pic(Object.fromEntries(px.concat(py).map(v => [v, same ? 'win' : 'look']))) });
      return F;
    }
  });

  /* ---------- union by size and path compression ---------- */
  D.ufcompress = el => PK.widget(el, {
    title: 'Keep the trees short', sub: 'Join 1 under 0, 2 under 1 and so on. The naive way builds a tall chain. Union by size keeps it flat, and find with path compression flattens what is left.',
    inputs: [{ k: 'm', label: 'Way', type: 'seg', val: 'naive', opts: [['naive', 'naive'], ['smart', 'size + compression']] }],
    frames: ({ m }) => {
      const n = 7, parent = Array.from({ length: n }, (_, i) => i), size = new Array(n).fill(1), F = [], smart = m === 'smart';
      const pic = (nc = {}) => [forest(parent, smart ? 'Union by size' : 'Naive union', nc)];
      const find = x => { while (parent[x] !== x) x = parent[x]; return x; };
      F.push({ mood: 'think', msg: `Seven items. Join them one after another: union(1, 0), union(2, 1) and so on.`, vars: {}, layers: pic() });
      for (let i = 0; i < n - 1; i++) {
        let ra = find(i + 1), rb = find(i);
        if (smart && size[ra] < size[rb]) [ra, rb] = [rb, ra];
        parent[rb] = ra; size[ra] += size[rb];
        F.push({ mood: 'work', msg: smart ? `union(${i + 1}, ${i}): the group of ${rb} is smaller, so it hangs under leader ${ra}.` : `union(${i + 1}, ${i}): leader ${rb} now points at ${ra}. The chain grows.`, vars: { height: (() => { let h = 0; for (let v = 0; v < n; v++) { let d = 0, x = v; while (parent[x] !== x) { x = parent[x]; d++; } h = Math.max(h, d); } return h; })() }, layers: pic({ [rb]: 'yes' }) });
      }
      const path = findPath(parent, 0);
      F.push({ mood: path.length > 3 ? 'sad' : 'happy', msg: `find(0) climbs ${path.length - 1} step${path.length === 2 ? '' : 's'}: ${path.join(' → ')}.`, vars: { steps: path.length - 1 }, layers: pic(Object.fromEntries(path.map(v => [v, 'look']))) });
      if (smart) {
        F.push({ mood: 'wow', fx: 'rain', msg: 'Union by size kept every item within one step of the leader. Path compression would have nothing left to fix.', vars: { steps: path.length - 1 }, layers: pic() });
      } else {
        const root = path[path.length - 1];
        path.slice(0, -1).forEach(v => { parent[v] = root; });
        F.push({ mood: 'wow', fx: 'rain', msg: `Path compression: while climbing, point everything on the path straight at leader ${root}. The next find(0) takes 1 step.`, vars: { steps: 1 }, layers: pic(Object.fromEntries(path.slice(0, -1).map(v => [v, 'yes']))) });
      }
      return F;
    }
  });

  /* ---------- groups and cycles ---------- */
  D.ufcycle = el => PK.widget(el, {
    title: 'Add edges, count groups, catch the cycle', sub: 'Each edge whose ends have different leaders joins two groups. An edge whose ends already share a leader closes a cycle.',
    inputs: [{ k: 'e', label: 'Edges (a-b)', type: 'text', val: '0-1, 1-2, 3-4, 2-0, 5-6, 4-6', w: 230 }],
    random: () => { const e = []; for (let i = 0; i < rnd(5, 8); i++) { const a = rnd(0, 6); let b = rnd(0, 6); if (b === a) b = (a + 2) % 7; e.push(a + '-' + b); } return { e: e.join(', ') }; },
    check: v => { const ps = String(v.e).split(','); return ps.length <= 9 && ps.every(p => /^\s*[0-6]\s*-\s*[0-6]\s*$/.test(p) && p.split('-')[0].trim() !== p.split('-')[1].trim()) ? '' : 'Write up to 9 edges like 0-1 using points 0 to 6, with two different ends.'; },
    frames: ({ e }) => {
      const edges = String(e).split(',').map(p => p.split('-').map(Number)), n = 7, parent = Array.from({ length: n }, (_, i) => i), F = [];
      const ring = PK.ring([0, 1, 2, 3, 4, 5, 6], 360, 230);
      const ec = {}, shown = [];
      let groups = n;
      const find = x => { while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; } return x; };
      const colour = () => { const leaders = {}; let k = 0; const pal = ['sel', 'piv', 'mv', 'yes', 'look', 'cur', 'done']; const c = {}; for (let v = 0; v < n; v++) { const r = find(v); if (!(r in leaders)) leaders[r] = pal[k++ % pal.length]; c[v] = leaders[r]; } return c; };
      const pic = nc => [{ t: 'graph', label: 'Points 0 to 6, coloured by group', w: 360, h: 230, nodes: ring, edges: shown.slice(), ncls: nc, ecls: Object.assign({}, ec) }];
      F.push({ mood: 'think', msg: '7 points and no edges yet, so 7 groups.', vars: { groups }, layers: pic({}) });
      for (const [a, b] of edges) {
        shown.push([a, b]);
        const ra = find(a), rb = find(b);
        if (ra === rb) { ec[a + '-' + b] = 'no'; F.push({ mood: 'sad', fx: 'shake', msg: `Edge ${a}-${b}: both already lead to ${ra}. This edge <b>closes a cycle</b>.`, vars: { groups }, layers: pic(Object.assign(colour(), { [a]: 'no', [b]: 'no' })) }); }
        else { parent[rb] = ra; groups--; ec[a + '-' + b] = 'yes'; F.push({ mood: 'happy', msg: `Edge ${a}-${b}: leaders ${ra} and ${rb} differ. Join them, ${groups} group${groups === 1 ? '' : 's'} left.`, vars: { groups }, layers: pic(colour()) }); }
      }
      const cyc = Object.values(ec).filter(c => c === 'no').length;
      F.push({ mood: 'wow', fx: 'rain', msg: `Done: <b>${groups}</b> group${groups === 1 ? '' : 's'} and ${cyc} edge${cyc === 1 ? '' : 's'} that closed a cycle. The green edges alone form a forest with no cycle.`, vars: { groups, 'cycle edges': cyc }, layers: pic(colour()) });
      return F;
    }
  });

  /* ---------- weighted union find ---------- */
  D.ufweight = el => PK.widget(el, {
    title: 'Ratios along the path', sub: 'cake = 4 buns, bun = 2.5 candies, juice = 3 candies. Each arrow carries the ratio to its parent. Multiply along the path to reach the leader.',
    inputs: [{ k: 'q', label: 'Compare', type: 'seg', val: 'cake/candy', opts: [['cake/candy', 'cake ÷ candy'], ['cake/juice', 'cake ÷ juice'], ['juice/bun', 'juice ÷ bun'], ['cake/tea', 'cake ÷ tea']] }],
    frames: ({ q }) => {
      const F = [], par = { cake: 'cake', bun: 'bun', candy: 'candy', juice: 'juice', tea: 'tea' }, w = { cake: 1, bun: 1, candy: 1, juice: 1, tea: 1 };
      const pos = { cake: 70, bun: 160, candy: 250, juice: 340, tea: 430 };
      const find = x => { if (par[x] !== x) { const p = par[x], r = find(p); w[x] *= w[p]; par[x] = r; } return par[x]; };
      const pic = (nc = {}) => [{ t: 'graph', label: 'Each arrow: item ÷ parent', w: 500, h: 170, dir: true,
        nodes: Object.keys(par).map(k => [k, pos[k], par[k] === k ? 40 : 130, k]), r: 26,
        edges: Object.keys(par).filter(k => par[k] !== k).map(k => [k, par[k], '×' + (+w[k].toFixed(3))]), ncls: nc }];
      F.push({ mood: 'think', msg: 'Five items, each its own leader.', vars: {}, layers: pic() });
      const join = (a, b, v) => { const ra = find(a), rb = find(b); if (ra !== rb) { par[ra] = rb; w[ra] = v * w[b] / w[a]; } F.push({ mood: 'work', msg: `Learn ${a} = ${v} × ${b}. Hang ${ra} under ${rb} with weight ${+w[ra].toFixed(3)}.`, vars: {}, layers: pic({ [ra]: 'yes' }) }); };
      join('cake', 'bun', 4); join('bun', 'candy', 2.5); join('juice', 'candy', 3);
      const [a, b] = q.split('/');
      const ra = find(a), rb = find(b);
      F.push({ mood: 'look', msg: `find(${a}) gives leader ${ra}, so ${a} = ${+w[a].toFixed(3)} × ${ra}. find(${b}) gives leader ${rb}, so ${b} = ${+w[b].toFixed(3)} × ${rb}.`, vars: { [a]: +w[a].toFixed(3), [b]: +w[b].toFixed(3) }, layers: pic({ [a]: 'look', [b]: 'look' }) });
      F.push(ra === rb
        ? { mood: 'wow', fx: 'rain', msg: `Same leader, so ${a} ÷ ${b} = ${+w[a].toFixed(3)} ÷ ${+w[b].toFixed(3)} = <b>${+(w[a] / w[b]).toFixed(3)}</b>.`, vars: { answer: +(w[a] / w[b]).toFixed(3) }, layers: pic({ [a]: 'win', [b]: 'win' }) }
        : { mood: 'sad', fx: 'shake', msg: `Different leaders: nothing links ${a} and ${b}, so the answer is <b>−1</b>, unknown.`, vars: { answer: -1 }, layers: pic({ [a]: 'no', [b]: 'no' }) });
      return F;
    }
  });

  /* ---------- offline queries ---------- */
  const ROADS = [[0, 1, 30], [1, 2, 50], [2, 3, 20], [3, 4, 70], [0, 4, 90]];
  D.ufoffline = el => PK.widget(el, {
    title: 'Taller truck, more roads open', sub: 'A truck may use a road only if the road\'s number is below the truck\'s height. Answer the trucks from short to tall, opening roads as you go.',
    inputs: [{ k: 'h', label: 'Truck heights', type: 'list', val: '40, 60, 80, 100', w: 160 }, { k: 'p', label: 'From and to', type: 'text', val: '0 3', w: 60 }],
    random: () => ({ h: Array.from({ length: 4 }, () => rnd(1, 10) * 10), p: rnd(0, 4) + ' ' + rnd(0, 4) }),
    check: v => { const h = PK.parseList(v.h); return h && h.length >= 1 && h.length <= 5 && h.every(x => x >= 0 && x <= 200) && /^\s*[0-4]\s+[0-4]\s*$/.test(v.p) ? '' : 'Give 1 to 5 heights from 0 to 200 and two towns from 0 to 4.'; },
    frames: ({ h, p }) => {
      const hs = PK.parseList(h).sort((a, b) => a - b), [s, t] = String(p).trim().split(/\s+/).map(Number), F = [], parent = [0, 1, 2, 3, 4];
      const roads = ROADS.slice().sort((a, b) => a[2] - b[2]), open = {};
      const find = x => { while (parent[x] !== x) x = parent[x]; return x; };
      const nodes = [[0, 60, 60, 0], [1, 200, 30, 1], [2, 340, 60, 2], [3, 300, 180, 3], [4, 100, 180, 4]];
      const pic = nc => [{ t: 'graph', label: 'Towns, roads and their height numbers', w: 400, h: 220, nodes, edges: ROADS.map(r => [r[0], r[1], r[2]]), ncls: nc, ecls: Object.assign({}, open) }];
      F.push({ mood: 'think', msg: `Trucks sorted from short to tall: ${hs.join(', ')}. Every road starts closed.`, vars: {}, layers: pic({ [s]: 'look', [t]: 'look' }) });
      let k = 0;
      for (const ht of hs) {
        const opened = [];
        while (k < roads.length && roads[k][2] < ht) { const [a, b] = roads[k]; parent[find(a)] = find(b); open[a + '-' + b] = 'yes'; opened.push(roads[k][2]); k++; }
        const ok = find(s) === find(t);
        F.push({ mood: ok ? 'happy' : 'sad', msg: `Truck ${ht}: ${opened.length ? `open road${opened.length > 1 ? 's' : ''} ${opened.join(', ')}` : 'no new road opens'}. Town ${s} and town ${t} ${ok ? 'share a leader, <b>yes</b>' : 'are in different groups, <b>no</b>'}.`, vars: { height: ht, 'roads open': k }, layers: pic({ [s]: ok ? 'win' : 'no', [t]: ok ? 'win' : 'no' }) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Each road was opened once in total, so all the trucks together cost one sort and one sweep.`, vars: { 'roads open': k }, layers: pic({}) });
      return F;
    }
  });

  /* ---------- islands on a grid ---------- */
  D.ufgrid = el => PK.widget(el, {
    title: 'Land appears, islands join', sub: 'Each new square adds 1 island. Each land neighbour from a different island merges with it, taking 1 away.',
    inputs: [{ k: 'c', label: 'Squares (row col)', type: 'text', val: '0 0, 0 1, 1 2, 2 1, 1 1, 2 3', w: 230 }],
    random: () => { const s = new Set(); while (s.size < rnd(5, 9)) s.add(rnd(0, 2) + ' ' + rnd(0, 3)); return { c: [...s].join(', ') }; },
    check: v => { const ps = String(v.c).split(','); return ps.length <= 12 && ps.every(p => /^\s*[0-2]\s+[0-3]\s*$/.test(p)) ? '' : 'Write up to 12 squares like 1 2, rows 0 to 2 and columns 0 to 3.'; },
    frames: ({ c }) => {
      const cells = String(c).split(',').map(p => p.trim().split(/\s+/).map(Number)), R = 3, C = 4, parent = {}, F = [];
      const grid = Array.from({ length: R }, () => new Array(C).fill('🌊'));
      const find = x => { while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; } return x; };
      let islands = 0;
      const tint = () => { const pal = ['sel', 'piv', 'mv', 'yes', 'look', 'cur'], seen = {}, cls = {}; let k = 0; Object.keys(parent).forEach(id => { const r = find(+id); if (!(r in seen)) seen[r] = pal[k++ % pal.length]; cls[Math.floor(id / C) + ',' + (id % C)] = seen[r]; }); return cls; };
      const pic = extra => [{ t: 'grid', label: 'Sea and land', rows: grid.map(r => r.slice()), cls: Object.assign(tint(), extra || {}), sq: true }];
      F.push({ mood: 'think', msg: 'All sea. 0 islands.', vars: { islands }, layers: pic() });
      for (const [r, col] of cells) {
        const id = r * C + col;
        if (id in parent) { F.push({ mood: 'look', msg: `(${r}, ${col}) is already land. Nothing changes.`, vars: { islands }, layers: pic({ [r + ',' + col]: 'win' }) }); continue; }
        parent[id] = id; islands++; grid[r][col] = '🏝️';
        let merged = 0;
        for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const nr = r + dr, nc = col + dc, nb = nr * C + nc;
          if (nr >= 0 && nr < R && nc >= 0 && nc < C && nb in parent) { const a = find(id), b = find(nb); if (a !== b) { parent[b] = a; islands--; merged++; } }
        }
        F.push({ mood: merged ? 'happy' : 'work', msg: `Land at (${r}, ${col}): +1 island${merged ? `, then ${merged} merge${merged > 1 ? 's' : ''} with neighbours, −${merged}` : ', no land next to it'}. Now <b>${islands}</b>.`, vars: { islands }, layers: pic({ [r + ',' + col]: 'win' }) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Final count: <b>${islands}</b> island${islands === 1 ? '' : 's'}, each shown in its own colour.`, vars: { islands }, layers: pic() });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Merge groups and ask "same group?" in almost constant time',
    'panels': [
        {'s': [['e', '🤝'], ['t', 'find / union', {'b': 1}]], 'h': 'Leaders', 't': 'Same leader, same group.', 'more': 'Climb parent pointers.'},
        {'s': [['e', '⚡'], ['t', 'α(n) ≤ 4', {'b': 1}]], 'h': 'Size + compression', 't': 'Short, flat trees.', 'more': 'Almost O(1).'},
        {'s': [['e', '🔁'], ['t', 'same root?', {'b': 1}]], 'h': 'Cycles', 't': 'Edge inside one group.', 'more': 'Kruskal skips it.'},
        {'s': [['e', '🚚'], ['t', 'sort queries', {'b': 1}]], 'h': 'Offline', 't': 'Only ever add.', 'more': 'Answer in a smart order.'},
    ],
    'remember': 'Union find only merges groups. Keep trees short with union by size and path compression, and turn "split" problems around so they only ever add.',
}

REAL = [
    ['📸', 'Photo editing and image analysis', 'The "magic wand" tool and blob counting in images group touching pixels of similar colour, often with union find.'],
    ['🌐', 'Networks and social media', 'Checking whether two computers or two people are linked through others, and counting separate networks, is a union find job.'],
    ['🧬', 'Merging duplicate records', 'Companies merge customer records that share an email or a phone number, exactly like LeetCode 721 Accounts Merge.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to union find, also called disjoint set union. It keeps track of groups that only ever merge. You will build it with parent pointers, make it nearly instant with union by size and path compression, count groups and catch cycles, carry ratios along the way, answer questions in a clever order and count islands as land appears.'},
    {'id': 'leaders', 'h': 'Leaders', 'en': 'Every item points to a parent, and a leader points to itself. To find a leader, climb the pointers. To join two groups, find both leaders and point one at the other. Two items are in the same group exactly when they have the same leader.'},
    {'id': 'size-compress', 'h': 'Size and compression', 'en': 'Union by size hangs the smaller tree under the bigger one, so trees stay short. Path compression points every item on a find path straight at the leader. Together they make each operation cost about the inverse Ackermann of n, which is at most four in practice.'},
    {'id': 'cycles', 'h': 'Cycles', 'en': 'Start with one group per item. Each union that joins two different groups lowers the count by one. If both ends of a new edge already share a leader, that edge closes a cycle. Kruskal\'s algorithm skips exactly those edges.'},
    {'id': 'weighted', 'h': 'Weighted', 'en': 'A weighted union find keeps a number on each parent pointer, such as the price ratio between an item and its parent. Multiplying along the path gives the ratio to the leader, so any two items in one group can be compared.'},
    {'id': 'offline', 'h': 'Offline', 'en': 'Union find can merge but not split. When all questions are known in advance, sort them so the allowed edges only grow. Then each edge is added once, and every question is a quick leader check.'},
    {'id': 'islands', 'h': 'Islands', 'en': 'When land appears one square at a time, each new square adds one island. Then each land neighbour from a different island merges with it and takes one away. Number each cell as row times columns plus column.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode problems, from finding a path to edge length limited paths. Each one is solved in Python, JavaScript, Java and TypeScript with one shared union find class, and you can replay every solution line by line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each problem, ask what the items are, what joins two of them, and what question you need answered: same group, how many groups, or a cycle. Open the hint if you are stuck.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'How do you know two items are in the same group?', 'o': ['They are next to each other', 'find gives the same leader for both', 'Their numbers are equal', 'They were joined last'], 'a': 1, 'hint': 'Leaders name the groups.', 'why': 'Each group has exactly one leader, so the same leader means the same group.'},
    {'lv': 'e', 'q': 'What does a leader\'s parent pointer point to?', 'o': ['Nothing', 'Itself', 'The smallest item', 'Its first child'], 'a': 1, 'hint': 'That is how find knows to stop.', 'why': 'find climbs until parent[x] == x, which marks a leader.'},
    {'lv': 'e', 'q': 'You start with 10 groups and make 4 unions that each join two different groups. How many groups are left?', 'o': ['4', '6', '10', '14'], 'a': 1, 'hint': 'Each such union removes one group.', 'why': '10 − 4 = 6.'},
    {'lv': 'e', 'q': 'What can union find not do?', 'o': ['Join two groups', 'Split a group apart', 'Count groups', 'Check two items'], 'a': 1, 'hint': 'Pointers only ever merge trees.', 'why': 'Plain union find has no way to undo a merge, which is why offline tricks help.'},
    {'lv': 'm', 'q': 'What does union by size do?', 'o': ['Sorts the items', 'Hangs the smaller tree under the bigger one', 'Joins items by their value', 'Removes small groups'], 'a': 1, 'hint': 'It keeps trees short.', 'why': 'An item only gets deeper when its group at least doubles, so depth stays at most log₂ n.'},
    {'lv': 'm', 'q': 'What does path compression change?', 'o': ['The leader of a group', 'Every item on a find path now points straight at the leader', 'The size of each group', 'Nothing'], 'a': 1, 'hint': 'The next find gets faster.', 'why': 'After one find, all those items are one step from the leader.'},
    {'lv': 'm', 'q': 'An edge joins two items that already share a leader. What does it mean in a graph?', 'o': ['The graph is a tree', 'The edge closes a cycle', 'The graph is empty', 'The items are leaders'], 'a': 1, 'hint': 'There was already a path between them.', 'why': 'A path plus one more edge between its ends forms a cycle.'},
    {'lv': 'm', 'q': 'In LeetCode 990, why handle "==" before "!="?', 'o': ['It is faster', 'Equalities chain together, and must all be known before checking any "not equal"', 'The input is sorted that way', 'It does not matter'], 'a': 1, 'hint': 'a==b and b==c force a==c.', 'why': 'A "!=" can only be judged after every equality that might connect its letters has been applied.'},
    {'lv': 'h', 'q': 'With union by size and path compression, what is the cost per operation?', 'o': ['O(1) exactly', 'O(α(n)), the inverse Ackermann function', 'O(log n)', 'O(n)'], 'a': 1, 'hint': 'Tarjan, 1975.', 'why': 'The amortized cost is O(α(n)), and α(n) ≤ 4 for any input size that fits in our universe.'},
    {'lv': 'h', 'q': 'In a weighted union find with ratios, weight(a) = 6 and weight(b) = 2 in the same group. What is a ÷ b?', 'o': ['12', '3', '4', '8'], 'a': 1, 'hint': 'Both are measured against the same leader.', 'why': 'a = 6 × root and b = 2 × root, so a ÷ b = 6 ÷ 2 = 3.'},
    {'lv': 'h', 'q': 'For Number of Operations to Make Network Connected, why is n − 1 cables the test for −1?', 'o': ['It is a rule of networking', 'A connected network of n computers needs at least n − 1 cables', 'More cables are slower', 'It is not needed'], 'a': 1, 'hint': 'A tree on n points has n − 1 edges.', 'why': 'With fewer than n − 1 cables no rearrangement can connect everyone.'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'p = [0, 0, 1, 2]\nx, steps = 3, 0\nwhile p[x] != x:\n    x = p[x]\n    steps += 1\nprint(x, steps)', 'o': ['0 3', '3 0', '2 1', '0 2'], 'a': 0, 'hint': 'Climb 3 → 2 → 1 → 0.', 'why': 'Three climbs reach 0, which points to itself.'},
    {'lv': 'x', 'q': 'Why do offline queries help union find?', 'o': ['They use less memory', 'Sorting the questions makes the allowed edges only grow, so no split is ever needed', 'They run in parallel', 'They skip the find step'], 'a': 1, 'hint': 'Union find can only add.', 'why': 'In the right order, each new question allows a superset of the old edges, which fits union find perfectly.'},
    {'lv': 'x', 'q': 'Which version of union find supports undoing the last union?', 'o': ['Path compression only', 'Union by size without path compression, plus a stack of changes', 'Any version', 'None'], 'a': 1, 'hint': 'Compression changes too many pointers.', 'why': 'Without compression, a union changes one parent and one size, which a stack can put back.'},
    {'lv': 'x', 'q': 'Accounts Merge: why union emails instead of names?', 'o': ['Names are longer', 'Different people can share a name, emails identify a person', 'Emails are sorted', 'Names cannot be hashed'], 'a': 1, 'hint': 'Two Johns are not always the same John.', 'why': 'Only a shared email proves two accounts belong to one person.'},
    {'lv': 'x', 'q': 'With union by size only, what is the largest possible tree height for 1024 items?', 'o': ['1', '10', '32', '1023'], 'a': 1, 'hint': 'An item gets deeper only when its group doubles.', 'why': 'Depth grows at most log₂ 1024 = 10 times.'},
]

CALC = [
    {'lv': 'e', 'q': '8 people, unions (1, 2), (3, 4), (2, 4), (6, 7). How many groups are left?', 'ans': '4', 'hint': 'Every union here joins two different groups.', 'steps': ['<span class="eq">8 − 4 = 4</span>', 'The groups are {0}, {1, 2, 3, 4}, {5} and {6, 7}.']},
    {'lv': 'e', 'q': 'A grid has 3 rows and 4 columns. What number does the cell at row 2, column 1 get?', 'ans': '9', 'hint': 'row × columns + column.', 'steps': ['<span class="eq">2 × 4 + 1 = 9</span>']},
    {'lv': 'm', 'q': '7 points, edges 0-1, 1-2, 3-4, 2-0, 5-6, 4-6. How many edges close a cycle?', 'ans': '1', 'hint': 'Only 2-0 finds both ends already joined.', 'steps': ['0-1, 1-2, 3-4, 5-6 and 4-6 each join two groups.', '2-0 finds 2 and 0 already in one group.']},
    {'lv': 'm', 'q': 'cake = 4 buns and bun = 2.5 candies. How many candies is a cake worth?', 'ans': '10', 'hint': 'Multiply along the path.', 'steps': ['<span class="eq">4 × 2.5 = 10</span>']},
    {'lv': 'h', 'q': 'n = 6 computers, 5 cables, and union find finds 3 groups. How many moves are needed?', 'ans': '2', 'hint': 'groups − 1.', 'steps': ['5 ≥ 6 − 1, so it is possible.', '<span class="eq">3 − 1 = 2</span>']},
    {'lv': 'h', 'q': 'Naive union find joins 1 under 0, 2 under 1, up to 15 under 14, all without path compression. How many climbing steps does find(0) take?', 'ans': '15', 'hint': 'The leaders keep moving to the newest item.', 'steps': ['Each union points the old leader at the new item, so 0 ends up at the bottom of a chain of 16.', 'Climbing from 0 to 15 takes 15 steps.']},
    {'lv': 'x', 'q': 'With union by size only, what is the greatest possible depth of an item in a group of 1,000,000 items?', 'ans': '19', 'hint': '⌊log₂ 1,000,000⌋.', 'steps': ['An item gets one level deeper only when its group at least doubles.', '<span class="eq">2<sup>19</sup> = 524,288 ≤ 10<sup>6</sup> &lt; 2<sup>20</sup>, so at most 19</span>']},
    {'lv': 'x', 'q': 'Accounts: [John, a, b], [John, b, c], [John, d]. How many separate people are there?', 'ans': '2', 'hint': 'Shared email b links the first two.', 'steps': ['{a, b, c} is one person.', '{d} is another person, even with the same name.']},
]

TALK = {
    'leaders': 'Picture a classroom where friends form groups, and a friend of a friend counts as part of your group. We want two things to be quick: joining two groups, and asking whether two children are in the same group. Union find does this with one pointer per child. At the start, every child points to themselves, which means each child leads their own group of one. To find someone\'s leader, follow their pointer, then that child\'s pointer, and keep climbing until you reach someone who points to themselves. To join two groups, find both leaders and make one leader point at the other. Now everyone in the first group climbs into the second group\'s leader. In the animation, after joining one and two, three and four, then two and four, the children one, two, three and four all lead back to the same leader, so they are in one group.',
    'size-compress': 'The simple version has a weakness. If we keep hanging the old leader under each new item, the groups become long chains, and finding a leader means climbing the whole chain. Two small rules fix this. The first is union by size. When joining, always hang the smaller group under the bigger one. Then an item can only get one level deeper when its group at least doubles in size, so no tree is ever taller than log n. The second rule is path compression. Whenever find climbs a path, it goes back and points every item on that path straight at the leader. The next find from any of them takes a single step. Together, the cost per operation is the inverse Ackermann function of n, which never goes above four for any real input. In the program, the naive version needs hundreds of climbing steps where the smart one needs only a few.',
    'cycles': 'Union find is a natural group counter. Begin with one group per item. Every time a union joins two different groups, the count drops by one. But sometimes a union finds that both ends already have the same leader. That means the two items were already connected through some path. In a graph, adding an edge between two already connected points closes a loop, a cycle. This gives us a very cheap cycle detector for graphs where edges arrive one at a time. It is also the heart of Kruskal\'s minimum spanning tree algorithm: sort the edges from cheapest to most expensive, take each edge whose ends are in different groups, and skip each edge that would close a cycle. In the animation, the edge from two back to zero is the one that closes a cycle, and seven points end up in two groups.',
    'weighted': 'Sometimes groups carry numbers. Suppose one cake costs as much as four buns, and one bun costs as much as two and a half candies. How many candies is a cake worth? We can store this in a weighted union find. Next to each parent pointer, keep a weight: the item divided by its parent. When find climbs from an item to its leader, it multiplies the weights along the way, so afterwards the weight of every item is its value divided by the leader. To compare two items in the same group, divide their weights. Cake ends up as ten candies, and juice, at three candies, makes cake worth about three point three three juices. If two items have different leaders, nothing links them, and the honest answer is unknown. With differences instead of ratios, the same idea checks claims like Ann is three years older than Bob.',
    'offline': 'Union find can join groups, but it can never split them. Some questions look like they need splitting. Imagine towns linked by roads, each with a height number, and trucks that may only drive on roads whose number is below the truck\'s height. A short truck can use few roads, and a tall truck can use many. If the trucks arrive in a random order, we might need to close roads again. The trick is to answer them offline, meaning we read all the questions first and choose our own order. Sort the trucks from shortest to tallest. As the trucks get taller, roads only ever open, never close. So we walk through the roads sorted by number, open each road once with a union, and answer every truck with a single leader check. All the trucks together cost one sort and one sweep. In the animation, watch the roads turn green as the trucks get taller.',
    'islands': 'Imagine a map that starts as open sea, and land appears one square at a time, like a volcano building new islands. After each new square, we want the number of islands. Every new square of land begins as an island of its own, so add one. Then look at its four neighbours: up, down, left and right. For every neighbour that is already land and belongs to a different island, union them, and subtract one, because two islands just became one. If two neighbours already belong to the same island, the second one changes nothing. To use union find on a grid, give every cell one number, row times the number of columns plus the column. In the animation, the square at row one, column one appears between three existing pieces of land, and joins them all into one island at once.',
    'leetcode': 'The LeetCode problems in this chapter share one small union find class with union by size and path halving. The easy ones are find if a path exists, which compares two leaders, and number of provinces, which counts groups. The medium ones are redundant connection, which returns the edge that closes a cycle, and satisfiability of equality equations, which glues equal letters first and then checks the not equal ones. The hard ones are accounts merge, which joins accounts by shared emails, and making a network connected, where the answer is the number of groups minus one. The expert ones are evaluate division, a weighted union find with ratios, and edge length limited paths, which answers queries offline in order of their limit. Each one is solved in four languages, and you can replay every line of every solution.',
}

T = t.finish({
    'slug': 'union-find', 'title': 'Union Find in Depth', 'short': 'Union find', 'emoji': '🤝', 'topic': 'union-find', 'prefix': 'dsauf',
    'module': ('🌳', 'Trees and graphs'),
    'lead': 'Keep track of groups that only ever merge. Build union find with parent pointers, make it nearly instant with union by size and path compression, count groups and catch cycles, carry ratios along the pointers, answer questions offline and count islands as land appears.',
    'desc': 'Union find (disjoint set union) in DSA: find and union with parent pointers, union by size and rank, path compression and the inverse Ackermann bound, cycle detection, weighted union find, offline queries and dynamic islands, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 25,
    'summary': 'Parent pointers with find and union, union by size and path compression, counting groups and catching cycles, weighted union find for ratios, offline queries sorted by limit and islands appearing on a grid. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['union find', 'disjoint set union', 'dsu', 'disjoint set', 'find', 'union', 'union by rank', 'union by size', 'path compression', 'path halving', 'inverse ackermann', 'cycle detection', 'connected components', 'weighted union find', 'offline queries', 'number of islands ii', 'accounts merge', 'kruskal'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('graphs', 'graphs', '🕸️ Graphs'),
    'next': ('advanced-graphs', 'advanced-graphs', '🧭 Advanced graphs'),
})
