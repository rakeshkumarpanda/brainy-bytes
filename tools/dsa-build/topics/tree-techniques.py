# Tree techniques: Euler tour and subtree ranges, lowest common ancestor with binary lifting, tree diameter,
# dynamic programming on trees, rerooting and the centroid.
from kit4 import Topic

t = Topic()

# one small tree is shared by all the lessons:
#            0
#          /   \
#         1     2
#        / \     \
#       3   4     5
#          / \     \
#         6   7     8

# ---------------------------------------------------------------- lesson programs
t.code('euler', py=r'''
n = 9
edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (4, 6), (4, 7), (5, 8)]
val = [5, 3, 8, 1, 4, 2, 6, 7, 9]
kids = [[] for _ in range(n)]
for a, b in edges:
    kids[a].append(b)

tin, tout, order = [0] * n, [0] * n, []


def dfs(v):
    tin[v] = len(order)                      # the time we enter v
    order.append(v)
    for c in kids[v]:
        dfs(c)
    tout[v] = len(order) - 1                 # the last time stamp inside v's subtree


dfs(0)
flat = [val[v] for v in order]               # values laid out in visiting order
pre = [0]
for x in flat:
    pre.append(pre[-1] + x)

print("order:", order)
print("tin:  ", tin)
print("tout: ", tout)
for v in [1, 2, 4]:
    lo, hi = tin[v], tout[v]
    print(f"subtree of {v} = positions {lo}..{hi} = nodes {order[lo:hi + 1]}, sum {pre[hi + 1] - pre[lo]}")
for a, b in [(1, 7), (2, 7)]:
    inside = tin[a] <= tin[b] <= tout[a]
    print(f"is {a} an ancestor of {b}?", "yes" if inside else "no")
''', js=r'''
const n = 9;
const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const val = [5, 3, 8, 1, 4, 2, 6, 7, 9];
const kids = Array.from({ length: n }, () => []);
for (const [a, b] of edges) kids[a].push(b);

const tin = new Array(n).fill(0), tout = new Array(n).fill(0), order = [];

function dfs(v) {
  tin[v] = order.length;                      // the time we enter v
  order.push(v);
  for (const c of kids[v]) dfs(c);
  tout[v] = order.length - 1;                 // the last time stamp inside v's subtree
}

dfs(0);
const flat = order.map(v => val[v]);          // values laid out in visiting order
const pre = [0];
for (const x of flat) pre.push(pre[pre.length - 1] + x);

const show = a => `[${a.join(", ")}]`;
console.log("order:", show(order));
console.log("tin:  ", show(tin));
console.log("tout: ", show(tout));
for (const v of [1, 2, 4]) {
  const lo = tin[v], hi = tout[v];
  console.log(`subtree of ${v} = positions ${lo}..${hi} = nodes ${show(order.slice(lo, hi + 1))}, sum ${pre[hi + 1] - pre[lo]}`);
}
for (const [a, b] of [[1, 7], [2, 7]]) {
  const inside = tin[a] <= tin[b] && tin[b] <= tout[a];
  console.log(`is ${a} an ancestor of ${b}?`, inside ? "yes" : "no");
}
''', java=r'''
import java.util.*;

public class EulerTour {
    static int n = 9;
    static List<List<Integer>> kids = new ArrayList<>();
    static int[] tin = new int[n], tout = new int[n];
    static List<Integer> order = new ArrayList<>();

    static void dfs(int v) {
        tin[v] = order.size();                       // the time we enter v
        order.add(v);
        for (int c : kids.get(v)) dfs(c);
        tout[v] = order.size() - 1;                  // the last time stamp inside v's subtree
    }

    public static void main(String[] args) {
        int[][] edges = {{0, 1}, {0, 2}, {1, 3}, {1, 4}, {2, 5}, {4, 6}, {4, 7}, {5, 8}};
        int[] val = {5, 3, 8, 1, 4, 2, 6, 7, 9};
        for (int i = 0; i < n; i++) kids.add(new ArrayList<>());
        for (int[] e : edges) kids.get(e[0]).add(e[1]);

        dfs(0);
        int[] pre = new int[n + 1];
        for (int i = 0; i < n; i++) pre[i + 1] = pre[i] + val[order.get(i)];   // values in visiting order

        System.out.println("order: " + order);
        System.out.println("tin:   " + Arrays.toString(tin));
        System.out.println("tout:  " + Arrays.toString(tout));
        for (int v : new int[]{1, 2, 4}) {
            int lo = tin[v], hi = tout[v];
            System.out.println("subtree of " + v + " = positions " + lo + ".." + hi + " = nodes " + order.subList(lo, hi + 1) + ", sum " + (pre[hi + 1] - pre[lo]));
        }
        for (int[] q : new int[][]{{1, 7}, {2, 7}}) {
            boolean inside = tin[q[0]] <= tin[q[1]] && tin[q[1]] <= tout[q[0]];
            System.out.println("is " + q[0] + " an ancestor of " + q[1] + "? " + (inside ? "yes" : "no"));
        }
    }
}
''', ts=r'''
const n: number = 9;
const edges: number[][] = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const val: number[] = [5, 3, 8, 1, 4, 2, 6, 7, 9];
const kids: number[][] = Array.from({ length: n }, () => []);
for (const [a, b] of edges) kids[a].push(b);

const tin: number[] = new Array(n).fill(0), tout: number[] = new Array(n).fill(0), order: number[] = [];

function dfs(v: number): void {
  tin[v] = order.length;                      // the time we enter v
  order.push(v);
  for (const c of kids[v]) dfs(c);
  tout[v] = order.length - 1;                 // the last time stamp inside v's subtree
}

dfs(0);
const flat: number[] = order.map(v => val[v]); // values laid out in visiting order
const pre: number[] = [0];
for (const x of flat) pre.push(pre[pre.length - 1] + x);

const show = (a: number[]): string => `[${a.join(", ")}]`;
console.log("order:", show(order));
console.log("tin:  ", show(tin));
console.log("tout: ", show(tout));
for (const v of [1, 2, 4]) {
  const lo = tin[v], hi = tout[v];
  console.log(`subtree of ${v} = positions ${lo}..${hi} = nodes ${show(order.slice(lo, hi + 1))}, sum ${pre[hi + 1] - pre[lo]}`);
}
for (const [a, b] of [[1, 7], [2, 7]]) {
  const inside = tin[a] <= tin[b] && tin[b] <= tout[a];
  console.log(`is ${a} an ancestor of ${b}?`, inside ? "yes" : "no");
}
''')

t.code('lca', py=r'''
n, LOG = 9, 4                                # 2 to the power 4 = 16 is more than any depth here
edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (4, 6), (4, 7), (5, 8)]
up = [[0] * n for _ in range(LOG)]           # up[k][v] = the ancestor 2^k steps above v
depth = [0] * n
for a, b in edges:                           # edges are listed parent first, top to bottom
    up[0][b] = a
    depth[b] = depth[a] + 1
for k in range(1, LOG):
    for v in range(n):
        up[k][v] = up[k - 1][up[k - 1][v]]   # two jumps of 2^(k-1) make one jump of 2^k


def lift(v, steps):
    for k in range(LOG):
        if steps >> k & 1:                   # use the jumps that make up 'steps' in binary
            v = up[k][v]
    return v


def lca(a, b):
    if depth[a] < depth[b]:
        a, b = b, a
    a = lift(a, depth[a] - depth[b])         # 1. bring a up to b's depth
    if a == b:
        return a
    for k in range(LOG - 1, -1, -1):         # 2. jump both while they stay apart
        if up[k][a] != up[k][b]:
            a, b = up[k][a], up[k][b]
    return up[0][a]                          # 3. one more step reaches the meeting point


print("depth:", depth)
print("up[1]:", up[1])
for a, b in [(6, 7), (3, 7), (6, 8), (4, 7)]:
    m = lca(a, b)
    print(f"lca({a}, {b}) = {m}, distance {depth[a] + depth[b] - 2 * depth[m]}")
''', js=r'''
const n = 9, LOG = 4;                         // 2 to the power 4 = 16 is more than any depth here
const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const up = Array.from({ length: LOG }, () => new Array(n).fill(0));   // up[k][v] = ancestor 2^k above v
const depth = new Array(n).fill(0);
for (const [a, b] of edges) { up[0][b] = a; depth[b] = depth[a] + 1; }
for (let k = 1; k < LOG; k++)
  for (let v = 0; v < n; v++) up[k][v] = up[k - 1][up[k - 1][v]];   // two half jumps make one jump

function lift(v, steps) {
  for (let k = 0; k < LOG; k++) if ((steps >> k) & 1) v = up[k][v];   // the binary digits of steps
  return v;
}

function lca(a, b) {
  if (depth[a] < depth[b]) [a, b] = [b, a];
  a = lift(a, depth[a] - depth[b]);           // 1. bring a up to b's depth
  if (a === b) return a;
  for (let k = LOG - 1; k >= 0; k--)          // 2. jump both while they stay apart
    if (up[k][a] !== up[k][b]) { a = up[k][a]; b = up[k][b]; }
  return up[0][a];                            // 3. one more step reaches the meeting point
}

console.log("depth:", `[${depth.join(", ")}]`);
console.log("up[1]:", `[${up[1].join(", ")}]`);
for (const [a, b] of [[6, 7], [3, 7], [6, 8], [4, 7]]) {
  const m = lca(a, b);
  console.log(`lca(${a}, ${b}) = ${m}, distance ${depth[a] + depth[b] - 2 * depth[m]}`);
}
''', java=r'''
import java.util.*;

public class BinaryLifting {
    static int n = 9, LOG = 4;                       // 2 to the power 4 = 16 is more than any depth here
    static int[][] up = new int[LOG][n];             // up[k][v] = the ancestor 2^k steps above v
    static int[] depth = new int[n];

    static int lift(int v, int steps) {
        for (int k = 0; k < LOG; k++) if (((steps >> k) & 1) == 1) v = up[k][v];
        return v;
    }

    static int lca(int a, int b) {
        if (depth[a] < depth[b]) { int t = a; a = b; b = t; }
        a = lift(a, depth[a] - depth[b]);            // 1. bring a up to b's depth
        if (a == b) return a;
        for (int k = LOG - 1; k >= 0; k--)           // 2. jump both while they stay apart
            if (up[k][a] != up[k][b]) { a = up[k][a]; b = up[k][b]; }
        return up[0][a];                             // 3. one more step reaches the meeting point
    }

    public static void main(String[] args) {
        int[][] edges = {{0, 1}, {0, 2}, {1, 3}, {1, 4}, {2, 5}, {4, 6}, {4, 7}, {5, 8}};
        for (int[] e : edges) { up[0][e[1]] = e[0]; depth[e[1]] = depth[e[0]] + 1; }
        for (int k = 1; k < LOG; k++)
            for (int v = 0; v < n; v++) up[k][v] = up[k - 1][up[k - 1][v]];   // two half jumps
        System.out.println("depth: " + Arrays.toString(depth));
        System.out.println("up[1]: " + Arrays.toString(up[1]));
        for (int[] q : new int[][]{{6, 7}, {3, 7}, {6, 8}, {4, 7}}) {
            int m = lca(q[0], q[1]);
            System.out.println("lca(" + q[0] + ", " + q[1] + ") = " + m + ", distance " + (depth[q[0]] + depth[q[1]] - 2 * depth[m]));
        }
    }
}
''', ts=r'''
const n: number = 9, LOG: number = 4;         // 2 to the power 4 = 16 is more than any depth here
const edges: number[][] = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const up: number[][] = Array.from({ length: LOG }, () => new Array(n).fill(0));
const depth: number[] = new Array(n).fill(0);
for (const [a, b] of edges) { up[0][b] = a; depth[b] = depth[a] + 1; }
for (let k = 1; k < LOG; k++)
  for (let v = 0; v < n; v++) up[k][v] = up[k - 1][up[k - 1][v]];   // two half jumps make one jump

function lift(v: number, steps: number): number {
  for (let k = 0; k < LOG; k++) if ((steps >> k) & 1) v = up[k][v];
  return v;
}

function lca(a: number, b: number): number {
  if (depth[a] < depth[b]) [a, b] = [b, a];
  a = lift(a, depth[a] - depth[b]);           // 1. bring a up to b's depth
  if (a === b) return a;
  for (let k = LOG - 1; k >= 0; k--)          // 2. jump both while they stay apart
    if (up[k][a] !== up[k][b]) { a = up[k][a]; b = up[k][b]; }
  return up[0][a];                            // 3. one more step reaches the meeting point
}

console.log("depth:", `[${depth.join(", ")}]`);
console.log("up[1]:", `[${up[1].join(", ")}]`);
for (const [a, b] of [[6, 7], [3, 7], [6, 8], [4, 7]]) {
  const m = lca(a, b);
  console.log(`lca(${a}, ${b}) = ${m}, distance ${depth[a] + depth[b] - 2 * depth[m]}`);
}
''')

t.code('diameter', py=r'''
from collections import deque

n = 9
edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (4, 6), (4, 7), (5, 8)]
adj = [[] for _ in range(n)]
for a, b in edges:
    adj[a].append(b)
    adj[b].append(a)


def bfs(start):
    dist, came = [-1] * n, [-1] * n
    dist[start] = 0
    q = deque([start])
    far = start
    while q:
        v = q.popleft()
        if dist[v] > dist[far]:
            far = v                          # the first node seen at the greatest distance
        for w in adj[v]:
            if dist[w] == -1:
                dist[w], came[w] = dist[v] + 1, v
                q.append(w)
    return far, dist, came


a, _, _ = bfs(0)                             # 1. the farthest node from anywhere is one end
b, dist, came = bfs(a)                       # 2. the farthest node from that end is the other end
path = [b]
while path[-1] != a:
    path.append(came[path[-1]])
print("first search from 0 ends at", a)
print("second search from", a, "ends at", b)
print("diameter:", dist[b], "edges")
print("path:", path)
''', js=r'''
const n = 9;
const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const adj = Array.from({ length: n }, () => []);
for (const [a, b] of edges) { adj[a].push(b); adj[b].push(a); }

function bfs(start) {
  const dist = new Array(n).fill(-1), came = new Array(n).fill(-1);
  dist[start] = 0;
  const q = [start];
  let far = start;
  for (let i = 0; i < q.length; i++) {
    const v = q[i];
    if (dist[v] > dist[far]) far = v;         // the first node seen at the greatest distance
    for (const w of adj[v]) if (dist[w] === -1) { dist[w] = dist[v] + 1; came[w] = v; q.push(w); }
  }
  return [far, dist, came];
}

const [a] = bfs(0);                           // 1. the farthest node from anywhere is one end
const [b, dist, came] = bfs(a);               // 2. the farthest node from that end is the other end
const path = [b];
while (path[path.length - 1] !== a) path.push(came[path[path.length - 1]]);
console.log("first search from 0 ends at", a);
console.log("second search from", a, "ends at", b);
console.log("diameter:", dist[b], "edges");
console.log("path:", `[${path.join(", ")}]`);
''', java=r'''
import java.util.*;

public class TreeDiameter {
    static int n = 9;
    static List<List<Integer>> adj = new ArrayList<>();
    static int[] dist = new int[n], came = new int[n];

    static int bfs(int start) {
        Arrays.fill(dist, -1); Arrays.fill(came, -1);
        dist[start] = 0;
        ArrayDeque<Integer> q = new ArrayDeque<>(List.of(start));
        int far = start;
        while (!q.isEmpty()) {
            int v = q.poll();
            if (dist[v] > dist[far]) far = v;        // the first node seen at the greatest distance
            for (int w : adj.get(v)) if (dist[w] == -1) { dist[w] = dist[v] + 1; came[w] = v; q.add(w); }
        }
        return far;
    }

    public static void main(String[] args) {
        int[][] edges = {{0, 1}, {0, 2}, {1, 3}, {1, 4}, {2, 5}, {4, 6}, {4, 7}, {5, 8}};
        for (int i = 0; i < n; i++) adj.add(new ArrayList<>());
        for (int[] e : edges) { adj.get(e[0]).add(e[1]); adj.get(e[1]).add(e[0]); }
        int a = bfs(0);                              // 1. the farthest node from anywhere is one end
        int b = bfs(a);                              // 2. the farthest node from that end is the other end
        List<Integer> path = new ArrayList<>(List.of(b));
        while (path.get(path.size() - 1) != a) path.add(came[path.get(path.size() - 1)]);
        System.out.println("first search from 0 ends at " + a);
        System.out.println("second search from " + a + " ends at " + b);
        System.out.println("diameter: " + dist[b] + " edges");
        System.out.println("path: " + path);
    }
}
''', ts=r'''
const n: number = 9;
const edges: number[][] = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const adj: number[][] = Array.from({ length: n }, () => []);
for (const [a, b] of edges) { adj[a].push(b); adj[b].push(a); }

function bfs(start: number): [number, number[], number[]] {
  const dist: number[] = new Array(n).fill(-1), came: number[] = new Array(n).fill(-1);
  dist[start] = 0;
  const q: number[] = [start];
  let far = start;
  for (let i = 0; i < q.length; i++) {
    const v = q[i];
    if (dist[v] > dist[far]) far = v;         // the first node seen at the greatest distance
    for (const w of adj[v]) if (dist[w] === -1) { dist[w] = dist[v] + 1; came[w] = v; q.push(w); }
  }
  return [far, dist, came];
}

const [a] = bfs(0);                           // 1. the farthest node from anywhere is one end
const [b, dist, came] = bfs(a);               // 2. the farthest node from that end is the other end
const path: number[] = [b];
while (path[path.length - 1] !== a) path.push(came[path[path.length - 1]]);
console.log("first search from 0 ends at", a);
console.log("second search from", a, "ends at", b);
console.log("diameter:", dist[b], "edges");
console.log("path:", `[${path.join(", ")}]`);
''')

t.code('treedp', py=r'''
n = 9
edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (4, 6), (4, 7), (5, 8)]
val = [5, 3, 8, 1, 4, 2, 6, 7, 9]            # gifts in each house
kids = [[] for _ in range(n)]
for a, b in edges:
    kids[a].append(b)

take, skip = [0] * n, [0] * n


def dfs(v):
    take[v] = val[v]                         # take v: its children must be skipped
    for c in kids[v]:
        dfs(c)                               # children are solved before their parent
        take[v] += skip[c]
        skip[v] += max(take[c], skip[c])     # skip v: each child picks its better option
    print(f"house {v}: take {take[v]}, skip {skip[v]}")


dfs(0)
print("best total:", max(take[0], skip[0]))
''', js=r'''
const n = 9;
const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const val = [5, 3, 8, 1, 4, 2, 6, 7, 9];      // gifts in each house
const kids = Array.from({ length: n }, () => []);
for (const [a, b] of edges) kids[a].push(b);

const take = new Array(n).fill(0), skip = new Array(n).fill(0);

function dfs(v) {
  take[v] = val[v];                           // take v: its children must be skipped
  for (const c of kids[v]) {
    dfs(c);                                   // children are solved before their parent
    take[v] += skip[c];
    skip[v] += Math.max(take[c], skip[c]);    // skip v: each child picks its better option
  }
  console.log(`house ${v}: take ${take[v]}, skip ${skip[v]}`);
}

dfs(0);
console.log("best total:", Math.max(take[0], skip[0]));
''', java=r'''
import java.util.*;

public class TreeDP {
    static int n = 9;
    static int[] val = {5, 3, 8, 1, 4, 2, 6, 7, 9};   // gifts in each house
    static List<List<Integer>> kids = new ArrayList<>();
    static int[] take = new int[n], skip = new int[n];

    static void dfs(int v) {
        take[v] = val[v];                            // take v: its children must be skipped
        for (int c : kids.get(v)) {
            dfs(c);                                  // children are solved before their parent
            take[v] += skip[c];
            skip[v] += Math.max(take[c], skip[c]);   // skip v: each child picks its better option
        }
        System.out.println("house " + v + ": take " + take[v] + ", skip " + skip[v]);
    }

    public static void main(String[] args) {
        int[][] edges = {{0, 1}, {0, 2}, {1, 3}, {1, 4}, {2, 5}, {4, 6}, {4, 7}, {5, 8}};
        for (int i = 0; i < n; i++) kids.add(new ArrayList<>());
        for (int[] e : edges) kids.get(e[0]).add(e[1]);
        dfs(0);
        System.out.println("best total: " + Math.max(take[0], skip[0]));
    }
}
''', ts=r'''
const n: number = 9;
const edges: number[][] = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const val: number[] = [5, 3, 8, 1, 4, 2, 6, 7, 9];  // gifts in each house
const kids: number[][] = Array.from({ length: n }, () => []);
for (const [a, b] of edges) kids[a].push(b);

const take: number[] = new Array(n).fill(0), skip: number[] = new Array(n).fill(0);

function dfs(v: number): void {
  take[v] = val[v];                           // take v: its children must be skipped
  for (const c of kids[v]) {
    dfs(c);                                   // children are solved before their parent
    take[v] += skip[c];
    skip[v] += Math.max(take[c], skip[c]);    // skip v: each child picks its better option
  }
  console.log(`house ${v}: take ${take[v]}, skip ${skip[v]}`);
}

dfs(0);
console.log("best total:", Math.max(take[0], skip[0]));
''')

t.code('reroot', py=r'''
n = 9
edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (4, 6), (4, 7), (5, 8)]
kids = [[] for _ in range(n)]
for a, b in edges:
    kids[a].append(b)

size, down = [1] * n, [0] * n                # down[v] = sum of distances from v into its own subtree


def pass_up(v):
    for c in kids[v]:
        pass_up(c)
        size[v] += size[c]
        down[v] += down[c] + size[c]         # every node under c is one step further from v


ans = [0] * n


def pass_down(v):
    for c in kids[v]:
        # moving the root from v to c: size[c] nodes get 1 closer, the other n - size[c] get 1 further
        ans[c] = ans[v] - size[c] + (n - size[c])
        pass_down(c)


pass_up(0)
ans[0] = down[0]
pass_down(0)
print("sizes:", size)
print("sum of distances from each node:", ans)
best = min(range(n), key=lambda v: ans[v])
print("best meeting point:", best, "with total", ans[best])
''', js=r'''
const n = 9;
const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const kids = Array.from({ length: n }, () => []);
for (const [a, b] of edges) kids[a].push(b);

const size = new Array(n).fill(1), down = new Array(n).fill(0);   // down[v] = distances into v's subtree

function passUp(v) {
  for (const c of kids[v]) {
    passUp(c);
    size[v] += size[c];
    down[v] += down[c] + size[c];             // every node under c is one step further from v
  }
}

const ans = new Array(n).fill(0);

function passDown(v) {
  for (const c of kids[v]) {
    ans[c] = ans[v] - size[c] + (n - size[c]);   // size[c] nodes get closer, the rest get further
    passDown(c);
  }
}

passUp(0);
ans[0] = down[0];
passDown(0);
console.log("sizes:", `[${size.join(", ")}]`);
console.log("sum of distances from each node:", `[${ans.join(", ")}]`);
let best = 0;
for (let v = 1; v < n; v++) if (ans[v] < ans[best]) best = v;
console.log("best meeting point:", best, "with total", ans[best]);
''', java=r'''
import java.util.*;

public class Rerooting {
    static int n = 9;
    static List<List<Integer>> kids = new ArrayList<>();
    static int[] size = new int[n], down = new int[n], ans = new int[n];

    static void passUp(int v) {
        size[v] = 1;
        for (int c : kids.get(v)) {
            passUp(c);
            size[v] += size[c];
            down[v] += down[c] + size[c];            // every node under c is one step further from v
        }
    }

    static void passDown(int v) {
        for (int c : kids.get(v)) {
            ans[c] = ans[v] - size[c] + (n - size[c]);   // size[c] nodes get closer, the rest get further
            passDown(c);
        }
    }

    public static void main(String[] args) {
        int[][] edges = {{0, 1}, {0, 2}, {1, 3}, {1, 4}, {2, 5}, {4, 6}, {4, 7}, {5, 8}};
        for (int i = 0; i < n; i++) kids.add(new ArrayList<>());
        for (int[] e : edges) kids.get(e[0]).add(e[1]);
        passUp(0);
        ans[0] = down[0];
        passDown(0);
        System.out.println("sizes: " + Arrays.toString(size));
        System.out.println("sum of distances from each node: " + Arrays.toString(ans));
        int best = 0;
        for (int v = 1; v < n; v++) if (ans[v] < ans[best]) best = v;
        System.out.println("best meeting point: " + best + " with total " + ans[best]);
    }
}
''', ts=r'''
const n: number = 9;
const edges: number[][] = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const kids: number[][] = Array.from({ length: n }, () => []);
for (const [a, b] of edges) kids[a].push(b);

const size: number[] = new Array(n).fill(1), down: number[] = new Array(n).fill(0);

function passUp(v: number): void {
  for (const c of kids[v]) {
    passUp(c);
    size[v] += size[c];
    down[v] += down[c] + size[c];             // every node under c is one step further from v
  }
}

const ans: number[] = new Array(n).fill(0);

function passDown(v: number): void {
  for (const c of kids[v]) {
    ans[c] = ans[v] - size[c] + (n - size[c]);   // size[c] nodes get closer, the rest get further
    passDown(c);
  }
}

passUp(0);
ans[0] = down[0];
passDown(0);
console.log("sizes:", `[${size.join(", ")}]`);
console.log("sum of distances from each node:", `[${ans.join(", ")}]`);
let best = 0;
for (let v = 1; v < n; v++) if (ans[v] < ans[best]) best = v;
console.log("best meeting point:", best, "with total", ans[best]);
''')

t.code('centroid', py=r'''
n = 9
edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (4, 6), (4, 7), (5, 8)]
kids = [[] for _ in range(n)]
for a, b in edges:
    kids[a].append(b)

size = [1] * n


def count(v):
    for c in kids[v]:
        count(c)
        size[v] += size[c]


count(0)
for v in range(n):
    pieces = [size[c] for c in kids[v]]      # cutting v out leaves one piece per child...
    if v != 0:
        pieces.append(n - size[v])           # ...plus everything above v
    biggest = max(pieces)
    mark = "  <- centroid" if biggest <= n // 2 else ""
    print(f"remove {v}: pieces {pieces}, biggest {biggest}{mark}")
''', js=r'''
const n = 9;
const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const kids = Array.from({ length: n }, () => []);
for (const [a, b] of edges) kids[a].push(b);

const size = new Array(n).fill(1);

function count(v) {
  for (const c of kids[v]) { count(c); size[v] += size[c]; }
}

count(0);
for (let v = 0; v < n; v++) {
  const pieces = kids[v].map(c => size[c]);   // cutting v out leaves one piece per child...
  if (v !== 0) pieces.push(n - size[v]);      // ...plus everything above v
  const biggest = Math.max(...pieces);
  const mark = biggest <= Math.floor(n / 2) ? "  <- centroid" : "";
  console.log(`remove ${v}: pieces [${pieces.join(", ")}], biggest ${biggest}${mark}`);
}
''', java=r'''
import java.util.*;

public class Centroid {
    static int n = 9;
    static List<List<Integer>> kids = new ArrayList<>();
    static int[] size = new int[n];

    static void count(int v) {
        size[v] = 1;
        for (int c : kids.get(v)) { count(c); size[v] += size[c]; }
    }

    public static void main(String[] args) {
        int[][] edges = {{0, 1}, {0, 2}, {1, 3}, {1, 4}, {2, 5}, {4, 6}, {4, 7}, {5, 8}};
        for (int i = 0; i < n; i++) kids.add(new ArrayList<>());
        for (int[] e : edges) kids.get(e[0]).add(e[1]);
        count(0);
        for (int v = 0; v < n; v++) {
            List<Integer> pieces = new ArrayList<>();
            for (int c : kids.get(v)) pieces.add(size[c]);   // one piece per child...
            if (v != 0) pieces.add(n - size[v]);            // ...plus everything above v
            int biggest = Collections.max(pieces);
            String mark = biggest <= n / 2 ? "  <- centroid" : "";
            System.out.println("remove " + v + ": pieces " + pieces + ", biggest " + biggest + mark);
        }
    }
}
''', ts=r'''
const n: number = 9;
const edges: number[][] = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [4, 6], [4, 7], [5, 8]];
const kids: number[][] = Array.from({ length: n }, () => []);
for (const [a, b] of edges) kids[a].push(b);

const size: number[] = new Array(n).fill(1);

function count(v: number): void {
  for (const c of kids[v]) { count(c); size[v] += size[c]; }
}

count(0);
for (let v = 0; v < n; v++) {
  const pieces: number[] = kids[v].map(c => size[c]);   // cutting v out leaves one piece per child...
  if (v !== 0) pieces.push(n - size[v]);               // ...plus everything above v
  const biggest = Math.max(...pieces);
  const mark = biggest <= Math.floor(n / 2) ? "  <- centroid" : "";
  console.log(`remove ${v}: pieces [${pieces.join(", ")}], biggest ${biggest}${mark}`);
}
''')

# ---------------------------------------------------------------- practice programs
TREE_PY = '''from collections import deque


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


def build(vals):                             # level order list, None means no child
    if not vals or vals[0] is None:
        return None
    root = TreeNode(vals[0])
    q, i = deque([root]), 1
    while q and i < len(vals):
        node = q.popleft()
        if i < len(vals) and vals[i] is not None:
            node.left = TreeNode(vals[i])
            q.append(node.left)
        i += 1
        if i < len(vals) and vals[i] is not None:
            node.right = TreeNode(vals[i])
            q.append(node.right)
        i += 1
    return root
'''
TREE_JS = '''class TreeNode {
  constructor(val, left = null, right = null) { this.val = val; this.left = left; this.right = right; }
}

function build(vals) {                        // level order list, null means no child
  if (!vals.length || vals[0] === null) return null;
  const root = new TreeNode(vals[0]), q = [root];
  let i = 1, h = 0;
  while (h < q.length && i < vals.length) {
    const node = q[h++];
    if (i < vals.length && vals[i] !== null) { node.left = new TreeNode(vals[i]); q.push(node.left); }
    i++;
    if (i < vals.length && vals[i] !== null) { node.right = new TreeNode(vals[i]); q.push(node.right); }
    i++;
  }
  return root;
}
'''
TREE_JAVA = '''    static class TreeNode {
        int val;
        TreeNode left, right;
        TreeNode(int v) { val = v; }
    }

    static TreeNode build(Integer[] vals) {          // level order list, null means no child
        if (vals.length == 0 || vals[0] == null) return null;
        TreeNode root = new TreeNode(vals[0]);
        ArrayDeque<TreeNode> q = new ArrayDeque<>(List.of(root));
        int i = 1;
        while (!q.isEmpty() && i < vals.length) {
            TreeNode node = q.poll();
            if (i < vals.length && vals[i] != null) { node.left = new TreeNode(vals[i]); q.add(node.left); }
            i++;
            if (i < vals.length && vals[i] != null) { node.right = new TreeNode(vals[i]); q.add(node.right); }
            i++;
        }
        return root;
    }
'''
TREE_TS = '''class TreeNode {
  val: number;
  left: TreeNode | null;
  right: TreeNode | null;
  constructor(val: number) { this.val = val; this.left = null; this.right = null; }
}

function build(vals: (number | null)[]): TreeNode | null {   // level order list, null means no child
  if (!vals.length || vals[0] === null) return null;
  const root = new TreeNode(vals[0]), q: TreeNode[] = [root];
  let i = 1, h = 0;
  while (h < q.length && i < vals.length) {
    const node = q[h++];
    const l = vals[i];
    if (i < vals.length && l !== null) { node.left = new TreeNode(l); q.push(node.left); }
    i++;
    const r = vals[i];
    if (i < vals.length && r !== null && r !== undefined) { node.right = new TreeNode(r); q.push(node.right); }
    i++;
  }
  return root;
}
'''

t.code('p_diameter', py=TREE_PY + r'''

def diameter_of_binary_tree(root):
    best = 0

    def height(node):                        # number of nodes on the longest way down
        nonlocal best
        if not node:
            return 0
        l, r = height(node.left), height(node.right)
        best = max(best, l + r)              # the longest path that bends at this node
        return 1 + max(l, r)

    height(root)
    return best


print(diameter_of_binary_tree(build([1, 2, 3, 4, 5])))
print(diameter_of_binary_tree(build([1, 2])))
''', js=TREE_JS + r'''
function diameterOfBinaryTree(root) {
  let best = 0;
  const height = node => {                    // number of nodes on the longest way down
    if (!node) return 0;
    const l = height(node.left), r = height(node.right);
    best = Math.max(best, l + r);             // the longest path that bends at this node
    return 1 + Math.max(l, r);
  };
  height(root);
  return best;
}

console.log(diameterOfBinaryTree(build([1, 2, 3, 4, 5])));
console.log(diameterOfBinaryTree(build([1, 2])));
''', java=r'''
import java.util.*;

public class DiameterOfBinaryTree {
''' + TREE_JAVA + r'''
    static int best;

    static int height(TreeNode node) {               // number of nodes on the longest way down
        if (node == null) return 0;
        int l = height(node.left), r = height(node.right);
        best = Math.max(best, l + r);                // the longest path that bends at this node
        return 1 + Math.max(l, r);
    }

    static int diameterOfBinaryTree(TreeNode root) { best = 0; height(root); return best; }

    public static void main(String[] args) {
        System.out.println(diameterOfBinaryTree(build(new Integer[]{1, 2, 3, 4, 5})));
        System.out.println(diameterOfBinaryTree(build(new Integer[]{1, 2})));
    }
}
''', ts=TREE_TS + r'''
function diameterOfBinaryTree(root: TreeNode | null): number {
  let best = 0;
  const height = (node: TreeNode | null): number => {   // number of nodes on the longest way down
    if (!node) return 0;
    const l = height(node.left), r = height(node.right);
    best = Math.max(best, l + r);             // the longest path that bends at this node
    return 1 + Math.max(l, r);
  };
  height(root);
  return best;
}

console.log(diameterOfBinaryTree(build([1, 2, 3, 4, 5])));
console.log(diameterOfBinaryTree(build([1, 2])));
''')

t.code('p_lca', py=TREE_PY + r'''

def find(node, v):
    if not node or node.val == v:
        return node
    return find(node.left, v) or find(node.right, v)


def lowest_common_ancestor(root, p, q):
    if not root or root is p or root is q:
        return root                          # found one of them, or ran off the tree
    left = lowest_common_ancestor(root.left, p, q)
    right = lowest_common_ancestor(root.right, p, q)
    if left and right:
        return root                          # one on each side: this node is where they meet
    return left or right


root = build([3, 5, 1, 6, 2, 0, 8, None, None, 7, 4])
for a, b in [(5, 1), (5, 4)]:
    print(lowest_common_ancestor(root, find(root, a), find(root, b)).val)
''', js=TREE_JS + r'''
function find(node, v) {
  if (!node || node.val === v) return node;
  return find(node.left, v) || find(node.right, v);
}

function lowestCommonAncestor(root, p, q) {
  if (!root || root === p || root === q) return root;   // found one of them, or ran off the tree
  const left = lowestCommonAncestor(root.left, p, q);
  const right = lowestCommonAncestor(root.right, p, q);
  if (left && right) return root;             // one on each side: this node is where they meet
  return left || right;
}

const root = build([3, 5, 1, 6, 2, 0, 8, null, null, 7, 4]);
for (const [a, b] of [[5, 1], [5, 4]]) console.log(lowestCommonAncestor(root, find(root, a), find(root, b)).val);
''', java=r'''
import java.util.*;

public class LowestCommonAncestor {
''' + TREE_JAVA + r'''
    static TreeNode find(TreeNode node, int v) {
        if (node == null || node.val == v) return node;
        TreeNode l = find(node.left, v);
        return l != null ? l : find(node.right, v);
    }

    static TreeNode lowestCommonAncestor(TreeNode root, TreeNode p, TreeNode q) {
        if (root == null || root == p || root == q) return root;   // found one, or ran off the tree
        TreeNode left = lowestCommonAncestor(root.left, p, q);
        TreeNode right = lowestCommonAncestor(root.right, p, q);
        if (left != null && right != null) return root;            // one on each side: they meet here
        return left != null ? left : right;
    }

    public static void main(String[] args) {
        TreeNode root = build(new Integer[]{3, 5, 1, 6, 2, 0, 8, null, null, 7, 4});
        for (int[] q : new int[][]{{5, 1}, {5, 4}})
            System.out.println(lowestCommonAncestor(root, find(root, q[0]), find(root, q[1])).val);
    }
}
''', ts=TREE_TS + r'''
function find(node: TreeNode | null, v: number): TreeNode | null {
  if (!node || node.val === v) return node;
  return find(node.left, v) || find(node.right, v);
}

function lowestCommonAncestor(root: TreeNode | null, p: TreeNode | null, q: TreeNode | null): TreeNode | null {
  if (!root || root === p || root === q) return root;   // found one of them, or ran off the tree
  const left = lowestCommonAncestor(root.left, p, q);
  const right = lowestCommonAncestor(root.right, p, q);
  if (left && right) return root;             // one on each side: this node is where they meet
  return left || right;
}

const root = build([3, 5, 1, 6, 2, 0, 8, null, null, 7, 4]);
for (const [a, b] of [[5, 1], [5, 4]]) console.log(lowestCommonAncestor(root, find(root, a), find(root, b))?.val);
''')

t.code('p_robber', py=TREE_PY + r'''

def rob(root):
    def best(node):                          # returns (take this house, skip this house)
        if not node:
            return 0, 0
        lt, ls = best(node.left)
        rt, rs = best(node.right)
        take = node.val + ls + rs            # children must be skipped
        skip = max(lt, ls) + max(rt, rs)     # each child picks its better option
        return take, skip

    return max(best(root))


print(rob(build([3, 2, 3, None, 3, None, 1])))
print(rob(build([3, 4, 5, 1, 3, None, 1])))
''', js=TREE_JS + r'''
function rob(root) {
  const best = node => {                      // returns [take this house, skip this house]
    if (!node) return [0, 0];
    const [lt, ls] = best(node.left), [rt, rs] = best(node.right);
    return [node.val + ls + rs, Math.max(lt, ls) + Math.max(rt, rs)];
  };
  return Math.max(...best(root));
}

console.log(rob(build([3, 2, 3, null, 3, null, 1])));
console.log(rob(build([3, 4, 5, 1, 3, null, 1])));
''', java=r'''
import java.util.*;

public class HouseRobberIII {
''' + TREE_JAVA + r'''
    static int[] best(TreeNode node) {               // returns {take this house, skip this house}
        if (node == null) return new int[]{0, 0};
        int[] l = best(node.left), r = best(node.right);
        int take = node.val + l[1] + r[1];           // children must be skipped
        int skip = Math.max(l[0], l[1]) + Math.max(r[0], r[1]);   // each child picks its better option
        return new int[]{take, skip};
    }

    static int rob(TreeNode root) { int[] b = best(root); return Math.max(b[0], b[1]); }

    public static void main(String[] args) {
        System.out.println(rob(build(new Integer[]{3, 2, 3, null, 3, null, 1})));
        System.out.println(rob(build(new Integer[]{3, 4, 5, 1, 3, null, 1})));
    }
}
''', ts=TREE_TS + r'''
function rob(root: TreeNode | null): number {
  const best = (node: TreeNode | null): [number, number] => {   // [take this house, skip this house]
    if (!node) return [0, 0];
    const [lt, ls] = best(node.left), [rt, rs] = best(node.right);
    return [node.val + ls + rs, Math.max(lt, ls) + Math.max(rt, rs)];
  };
  return Math.max(...best(root));
}

console.log(rob(build([3, 2, 3, null, 3, null, 1])));
console.log(rob(build([3, 4, 5, 1, 3, null, 1])));
''')

t.code('p_mht', py=r'''
def find_min_height_trees(n, edges):
    if n <= 2:
        return list(range(n))
    adj = [set() for _ in range(n)]
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    leaves = [v for v in range(n) if len(adj[v]) == 1]
    left = n
    while left > 2:                          # peel the outer layer of leaves, like an onion
        left -= len(leaves)
        nxt = []
        for leaf in leaves:
            nb = adj[leaf].pop()
            adj[nb].remove(leaf)
            if len(adj[nb]) == 1:
                nxt.append(nb)
        leaves = nxt
    return sorted(leaves)                    # the one or two centres are left


print(find_min_height_trees(4, [[1, 0], [1, 2], [1, 3]]))
print(find_min_height_trees(6, [[3, 0], [3, 1], [3, 2], [3, 4], [5, 4]]))
''', js=r'''
function findMinHeightTrees(n, edges) {
  if (n <= 2) return [...Array(n).keys()];
  const adj = Array.from({ length: n }, () => new Set());
  for (const [a, b] of edges) { adj[a].add(b); adj[b].add(a); }
  let leaves = [];
  for (let v = 0; v < n; v++) if (adj[v].size === 1) leaves.push(v);
  let left = n;
  while (left > 2) {                          // peel the outer layer of leaves, like an onion
    left -= leaves.length;
    const nxt = [];
    for (const leaf of leaves) {
      const nb = adj[leaf].values().next().value;
      adj[leaf].delete(nb);
      adj[nb].delete(leaf);
      if (adj[nb].size === 1) nxt.push(nb);
    }
    leaves = nxt;
  }
  return leaves.sort((a, b) => a - b);        // the one or two centres are left
}

console.log(`[${findMinHeightTrees(4, [[1, 0], [1, 2], [1, 3]]).join(", ")}]`);
console.log(`[${findMinHeightTrees(6, [[3, 0], [3, 1], [3, 2], [3, 4], [5, 4]]).join(", ")}]`);
''', java=r'''
import java.util.*;

public class MinimumHeightTrees {
    static List<Integer> findMinHeightTrees(int n, int[][] edges) {
        List<Integer> res = new ArrayList<>();
        if (n <= 2) { for (int i = 0; i < n; i++) res.add(i); return res; }
        List<Set<Integer>> adj = new ArrayList<>();
        for (int i = 0; i < n; i++) adj.add(new HashSet<>());
        for (int[] e : edges) { adj.get(e[0]).add(e[1]); adj.get(e[1]).add(e[0]); }
        List<Integer> leaves = new ArrayList<>();
        for (int v = 0; v < n; v++) if (adj.get(v).size() == 1) leaves.add(v);
        int left = n;
        while (left > 2) {                           // peel the outer layer of leaves, like an onion
            left -= leaves.size();
            List<Integer> nxt = new ArrayList<>();
            for (int leaf : leaves) {
                int nb = adj.get(leaf).iterator().next();
                adj.get(leaf).remove(nb);
                adj.get(nb).remove(leaf);
                if (adj.get(nb).size() == 1) nxt.add(nb);
            }
            leaves = nxt;
        }
        Collections.sort(leaves);                    // the one or two centres are left
        return leaves;
    }

    public static void main(String[] args) {
        System.out.println(findMinHeightTrees(4, new int[][]{{1, 0}, {1, 2}, {1, 3}}));
        System.out.println(findMinHeightTrees(6, new int[][]{{3, 0}, {3, 1}, {3, 2}, {3, 4}, {5, 4}}));
    }
}
''', ts=r'''
function findMinHeightTrees(n: number, edges: number[][]): number[] {
  if (n <= 2) return [...Array(n).keys()];
  const adj: Set<number>[] = Array.from({ length: n }, () => new Set<number>());
  for (const [a, b] of edges) { adj[a].add(b); adj[b].add(a); }
  let leaves: number[] = [];
  for (let v = 0; v < n; v++) if (adj[v].size === 1) leaves.push(v);
  let left = n;
  while (left > 2) {                          // peel the outer layer of leaves, like an onion
    left -= leaves.length;
    const nxt: number[] = [];
    for (const leaf of leaves) {
      const nb = adj[leaf].values().next().value as number;
      adj[leaf].delete(nb);
      adj[nb].delete(leaf);
      if (adj[nb].size === 1) nxt.push(nb);
    }
    leaves = nxt;
  }
  return leaves.sort((a, b) => a - b);        // the one or two centres are left
}

console.log(`[${findMinHeightTrees(4, [[1, 0], [1, 2], [1, 3]]).join(", ")}]`);
console.log(`[${findMinHeightTrees(6, [[3, 0], [3, 1], [3, 2], [3, 4], [5, 4]]).join(", ")}]`);
''')

t.code('p_kth', py=r'''
class TreeAncestor:
    def __init__(self, n, parent):
        self.LOG = max(1, n.bit_length())
        self.up = [parent[:]]                # up[0] is the plain parent list
        for k in range(1, self.LOG):
            prev = self.up[-1]
            self.up.append([-1 if prev[v] == -1 else prev[prev[v]] for v in range(n)])

    def getKthAncestor(self, node, k):
        j = 0
        while k and node != -1:
            if k & 1:                        # this binary digit of k is 1: take a 2^j jump
                node = self.up[j][node] if j < self.LOG else -1
            k >>= 1
            j += 1
        return node


ta = TreeAncestor(7, [-1, 0, 0, 1, 1, 2, 2])
print(ta.getKthAncestor(3, 1), ta.getKthAncestor(5, 2), ta.getKthAncestor(6, 3))
''', js=r'''
class TreeAncestor {
  constructor(n, parent) {
    this.LOG = Math.max(1, n.toString(2).length);
    this.up = [parent.slice()];               // up[0] is the plain parent list
    for (let k = 1; k < this.LOG; k++) {
      const prev = this.up[k - 1];
      this.up.push(prev.map(p => (p === -1 ? -1 : prev[p])));
    }
  }
  getKthAncestor(node, k) {
    for (let j = 0; k > 0 && node !== -1; j++, k >>= 1)
      if (k & 1) node = j < this.LOG ? this.up[j][node] : -1;   // this binary digit is 1: jump 2^j
    return node;
  }
}

const ta = new TreeAncestor(7, [-1, 0, 0, 1, 1, 2, 2]);
console.log(ta.getKthAncestor(3, 1), ta.getKthAncestor(5, 2), ta.getKthAncestor(6, 3));
''', java=r'''
public class KthAncestor {
    static class TreeAncestor {
        int LOG;
        int[][] up;

        TreeAncestor(int n, int[] parent) {
            LOG = Math.max(1, 32 - Integer.numberOfLeadingZeros(n));
            up = new int[LOG][];
            up[0] = parent.clone();                  // up[0] is the plain parent list
            for (int k = 1; k < LOG; k++) {
                up[k] = new int[n];
                for (int v = 0; v < n; v++) up[k][v] = up[k - 1][v] == -1 ? -1 : up[k - 1][up[k - 1][v]];
            }
        }

        int getKthAncestor(int node, int k) {
            for (int j = 0; k > 0 && node != -1; j++, k >>= 1)
                if ((k & 1) == 1) node = j < LOG ? up[j][node] : -1;   // this binary digit is 1: jump 2^j
            return node;
        }
    }

    public static void main(String[] args) {
        TreeAncestor ta = new TreeAncestor(7, new int[]{-1, 0, 0, 1, 1, 2, 2});
        System.out.println(ta.getKthAncestor(3, 1) + " " + ta.getKthAncestor(5, 2) + " " + ta.getKthAncestor(6, 3));
    }
}
''', ts=r'''
class TreeAncestor {
  LOG: number;
  up: number[][];
  constructor(n: number, parent: number[]) {
    this.LOG = Math.max(1, n.toString(2).length);
    this.up = [parent.slice()];               // up[0] is the plain parent list
    for (let k = 1; k < this.LOG; k++) {
      const prev = this.up[k - 1];
      this.up.push(prev.map(p => (p === -1 ? -1 : prev[p])));
    }
  }
  getKthAncestor(node: number, k: number): number {
    for (let j = 0; k > 0 && node !== -1; j++, k >>= 1)
      if (k & 1) node = j < this.LOG ? this.up[j][node] : -1;   // this binary digit is 1: jump 2^j
    return node;
  }
}

const ta = new TreeAncestor(7, [-1, 0, 0, 1, 1, 2, 2]);
console.log(ta.getKthAncestor(3, 1), ta.getKthAncestor(5, 2), ta.getKthAncestor(6, 3));
''')

t.code('p_reversals', py=r'''
def min_edge_reversals(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append((v, 0))                # walking u to v follows the arrow: free
        adj[v].append((u, 1))                # walking v to u goes against it: one reversal
    ans = [0] * n
    seen, order = [False] * n, [0]
    seen[0] = True
    came = [(-1, 0)] * n
    for v in order:                          # first pass: reversals needed from root 0
        for w, cost in adj[v]:
            if not seen[w]:
                seen[w] = True
                came[w] = (v, cost)
                ans[0] += cost
                order.append(w)
    for w in order[1:]:                      # second pass: move the root one edge at a time
        p, cost = came[w]
        ans[w] = ans[p] + (1 if cost == 0 else -1)
    return ans


print(min_edge_reversals(4, [[2, 0], [2, 1], [1, 3]]))
print(min_edge_reversals(3, [[1, 2], [2, 0]]))
''', js=r'''
function minEdgeReversals(n, edges) {
  const adj = Array.from({ length: n }, () => []);
  for (const [u, v] of edges) { adj[u].push([v, 0]); adj[v].push([u, 1]); }   // with the arrow free, against it 1
  const ans = new Array(n).fill(0), seen = new Array(n).fill(false), order = [0], came = new Array(n);
  seen[0] = true;
  for (let i = 0; i < order.length; i++) {    // first pass: reversals needed from root 0
    const v = order[i];
    for (const [w, cost] of adj[v]) if (!seen[w]) { seen[w] = true; came[w] = [v, cost]; ans[0] += cost; order.push(w); }
  }
  for (const w of order.slice(1)) {           // second pass: move the root one edge at a time
    const [p, cost] = came[w];
    ans[w] = ans[p] + (cost === 0 ? 1 : -1);
  }
  return ans;
}

console.log(`[${minEdgeReversals(4, [[2, 0], [2, 1], [1, 3]]).join(", ")}]`);
console.log(`[${minEdgeReversals(3, [[1, 2], [2, 0]]).join(", ")}]`);
''', java=r'''
import java.util.*;

public class MinEdgeReversals {
    static int[] minEdgeReversals(int n, int[][] edges) {
        List<List<int[]>> adj = new ArrayList<>();
        for (int i = 0; i < n; i++) adj.add(new ArrayList<>());
        for (int[] e : edges) { adj.get(e[0]).add(new int[]{e[1], 0}); adj.get(e[1]).add(new int[]{e[0], 1}); }
        int[] ans = new int[n], cameFrom = new int[n], cameCost = new int[n];
        boolean[] seen = new boolean[n];
        List<Integer> order = new ArrayList<>(List.of(0));
        seen[0] = true;
        for (int i = 0; i < order.size(); i++) {     // first pass: reversals needed from root 0
            int v = order.get(i);
            for (int[] wc : adj.get(v)) if (!seen[wc[0]]) {
                seen[wc[0]] = true; cameFrom[wc[0]] = v; cameCost[wc[0]] = wc[1]; ans[0] += wc[1]; order.add(wc[0]);
            }
        }
        for (int i = 1; i < order.size(); i++) {     // second pass: move the root one edge at a time
            int w = order.get(i);
            ans[w] = ans[cameFrom[w]] + (cameCost[w] == 0 ? 1 : -1);
        }
        return ans;
    }

    public static void main(String[] args) {
        System.out.println(Arrays.toString(minEdgeReversals(4, new int[][]{{2, 0}, {2, 1}, {1, 3}})));
        System.out.println(Arrays.toString(minEdgeReversals(3, new int[][]{{1, 2}, {2, 0}})));
    }
}
''', ts=r'''
function minEdgeReversals(n: number, edges: number[][]): number[] {
  const adj: [number, number][][] = Array.from({ length: n }, () => []);
  for (const [u, v] of edges) { adj[u].push([v, 0]); adj[v].push([u, 1]); }   // with the arrow free, against it 1
  const ans: number[] = new Array(n).fill(0), seen: boolean[] = new Array(n).fill(false), order: number[] = [0];
  const came: [number, number][] = new Array(n);
  seen[0] = true;
  for (let i = 0; i < order.length; i++) {    // first pass: reversals needed from root 0
    const v = order[i];
    for (const [w, cost] of adj[v]) if (!seen[w]) { seen[w] = true; came[w] = [v, cost]; ans[0] += cost; order.push(w); }
  }
  for (const w of order.slice(1)) {           // second pass: move the root one edge at a time
    const [p, cost] = came[w];
    ans[w] = ans[p] + (cost === 0 ? 1 : -1);
  }
  return ans;
}

console.log(`[${minEdgeReversals(4, [[2, 0], [2, 1], [1, 3]]).join(", ")}]`);
console.log(`[${minEdgeReversals(3, [[1, 2], [2, 0]]).join(", ")}]`);
''')

t.code('p_longest', py=r'''
def longest_path(parent, s):
    n = len(parent)
    kids = [[] for _ in range(n)]
    for v in range(1, n):
        kids[parent[v]].append(v)
    best = 1

    def chain(v):                            # longest downward path starting at v
        nonlocal best
        top1 = top2 = 0
        for c in kids[v]:
            length = chain(c)
            if s[c] == s[v]:
                continue                     # same letter next to each other: not allowed
            if length > top1:
                top1, top2 = length, top1
            elif length > top2:
                top2 = length
        best = max(best, top1 + top2 + 1)    # the two longest arms joined at v
        return top1 + 1

    chain(0)
    return best


print(longest_path([-1, 0, 0, 1, 1, 2], "abacbe"))
print(longest_path([-1, 0, 0, 0], "aabc"))
''', js=r'''
function longestPath(parent, s) {
  const n = parent.length, kids = Array.from({ length: n }, () => []);
  for (let v = 1; v < n; v++) kids[parent[v]].push(v);
  let best = 1;
  const chain = v => {                        // longest downward path starting at v
    let top1 = 0, top2 = 0;
    for (const c of kids[v]) {
      const len = chain(c);
      if (s[c] === s[v]) continue;            // same letter next to each other: not allowed
      if (len > top1) { top2 = top1; top1 = len; } else if (len > top2) top2 = len;
    }
    best = Math.max(best, top1 + top2 + 1);   // the two longest arms joined at v
    return top1 + 1;
  };
  chain(0);
  return best;
}

console.log(longestPath([-1, 0, 0, 1, 1, 2], "abacbe"));
console.log(longestPath([-1, 0, 0, 0], "aabc"));
''', java=r'''
import java.util.*;

public class LongestPathDifferentChars {
    static List<List<Integer>> kids;
    static String s;
    static int best;

    static int chain(int v) {                        // longest downward path starting at v
        int top1 = 0, top2 = 0;
        for (int c : kids.get(v)) {
            int len = chain(c);
            if (s.charAt(c) == s.charAt(v)) continue;  // same letter next to each other: not allowed
            if (len > top1) { top2 = top1; top1 = len; } else if (len > top2) top2 = len;
        }
        best = Math.max(best, top1 + top2 + 1);      // the two longest arms joined at v
        return top1 + 1;
    }

    static int longestPath(int[] parent, String str) {
        int n = parent.length;
        kids = new ArrayList<>();
        for (int i = 0; i < n; i++) kids.add(new ArrayList<>());
        for (int v = 1; v < n; v++) kids.get(parent[v]).add(v);
        s = str; best = 1;
        chain(0);
        return best;
    }

    public static void main(String[] args) {
        System.out.println(longestPath(new int[]{-1, 0, 0, 1, 1, 2}, "abacbe"));
        System.out.println(longestPath(new int[]{-1, 0, 0, 0}, "aabc"));
    }
}
''', ts=r'''
function longestPath(parent: number[], s: string): number {
  const n = parent.length, kids: number[][] = Array.from({ length: n }, () => []);
  for (let v = 1; v < n; v++) kids[parent[v]].push(v);
  let best = 1;
  const chain = (v: number): number => {      // longest downward path starting at v
    let top1 = 0, top2 = 0;
    for (const c of kids[v]) {
      const len = chain(c);
      if (s[c] === s[v]) continue;            // same letter next to each other: not allowed
      if (len > top1) { top2 = top1; top1 = len; } else if (len > top2) top2 = len;
    }
    best = Math.max(best, top1 + top2 + 1);   // the two longest arms joined at v
    return top1 + 1;
  };
  chain(0);
  return best;
}

console.log(longestPath([-1, 0, 0, 1, 1, 2], "abacbe"));
console.log(longestPath([-1, 0, 0, 0], "aabc"));
''')

t.code('p_score', py=r'''
def minimum_score(nums, edges):
    n = len(nums)
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    xr, tin, tout = nums[:], [0] * n, [0] * n
    clock = 0

    def dfs(v, p):                           # subtree XOR plus Euler tour times
        nonlocal clock
        tin[v] = clock
        clock += 1
        for w in adj[v]:
            if w != p:
                dfs(w, v)
                xr[v] ^= xr[w]
        tout[v] = clock - 1

    dfs(0, -1)
    total, best = xr[0], float('inf')
    for i in range(1, n):                    # cut the edge above i ...
        for j in range(i + 1, n):            # ... and the edge above j
            if tin[i] <= tin[j] <= tout[i]:          # j lies inside i's subtree
                parts = [xr[j], xr[i] ^ xr[j], total ^ xr[i]]
            elif tin[j] <= tin[i] <= tout[j]:        # i lies inside j's subtree
                parts = [xr[i], xr[j] ^ xr[i], total ^ xr[j]]
            else:                                    # two separate branches
                parts = [xr[i], xr[j], total ^ xr[i] ^ xr[j]]
            best = min(best, max(parts) - min(parts))
    return best


print(minimum_score([1, 5, 5, 4, 11], [[0, 1], [1, 2], [1, 3], [3, 4]]))
print(minimum_score([5, 5, 2, 4, 4, 2], [[0, 1], [1, 2], [5, 2], [4, 3], [1, 3]]))
''', js=r'''
function minimumScore(nums, edges) {
  const n = nums.length, adj = Array.from({ length: n }, () => []);
  for (const [a, b] of edges) { adj[a].push(b); adj[b].push(a); }
  const xr = nums.slice(), tin = new Array(n).fill(0), tout = new Array(n).fill(0);
  let clock = 0;
  const dfs = (v, p) => {                     // subtree XOR plus Euler tour times
    tin[v] = clock++;
    for (const w of adj[v]) if (w !== p) { dfs(w, v); xr[v] ^= xr[w]; }
    tout[v] = clock - 1;
  };
  dfs(0, -1);
  const total = xr[0];
  let best = Infinity;
  for (let i = 1; i < n; i++)                 // cut the edge above i ...
    for (let j = i + 1; j < n; j++) {         // ... and the edge above j
      let parts;
      if (tin[i] <= tin[j] && tin[j] <= tout[i]) parts = [xr[j], xr[i] ^ xr[j], total ^ xr[i]];
      else if (tin[j] <= tin[i] && tin[i] <= tout[j]) parts = [xr[i], xr[j] ^ xr[i], total ^ xr[j]];
      else parts = [xr[i], xr[j], total ^ xr[i] ^ xr[j]];
      best = Math.min(best, Math.max(...parts) - Math.min(...parts));
    }
  return best;
}

console.log(minimumScore([1, 5, 5, 4, 11], [[0, 1], [1, 2], [1, 3], [3, 4]]));
console.log(minimumScore([5, 5, 2, 4, 4, 2], [[0, 1], [1, 2], [5, 2], [4, 3], [1, 3]]));
''', java=r'''
import java.util.*;

public class MinimumScoreAfterRemovals {
    static List<List<Integer>> adj;
    static int[] xr, tin, tout;
    static int clock;

    static void dfs(int v, int p) {                  // subtree XOR plus Euler tour times
        tin[v] = clock++;
        for (int w : adj.get(v)) if (w != p) { dfs(w, v); xr[v] ^= xr[w]; }
        tout[v] = clock - 1;
    }

    static int minimumScore(int[] nums, int[][] edges) {
        int n = nums.length;
        adj = new ArrayList<>();
        for (int i = 0; i < n; i++) adj.add(new ArrayList<>());
        for (int[] e : edges) { adj.get(e[0]).add(e[1]); adj.get(e[1]).add(e[0]); }
        xr = nums.clone(); tin = new int[n]; tout = new int[n]; clock = 0;
        dfs(0, -1);
        int total = xr[0], best = Integer.MAX_VALUE;
        for (int i = 1; i < n; i++)                  // cut the edge above i ...
            for (int j = i + 1; j < n; j++) {        // ... and the edge above j
                int a, b, c;
                if (tin[i] <= tin[j] && tin[j] <= tout[i]) { a = xr[j]; b = xr[i] ^ xr[j]; c = total ^ xr[i]; }
                else if (tin[j] <= tin[i] && tin[i] <= tout[j]) { a = xr[i]; b = xr[j] ^ xr[i]; c = total ^ xr[j]; }
                else { a = xr[i]; b = xr[j]; c = total ^ xr[i] ^ xr[j]; }
                best = Math.min(best, Math.max(a, Math.max(b, c)) - Math.min(a, Math.min(b, c)));
            }
        return best;
    }

    public static void main(String[] args) {
        System.out.println(minimumScore(new int[]{1, 5, 5, 4, 11}, new int[][]{{0, 1}, {1, 2}, {1, 3}, {3, 4}}));
        System.out.println(minimumScore(new int[]{5, 5, 2, 4, 4, 2}, new int[][]{{0, 1}, {1, 2}, {5, 2}, {4, 3}, {1, 3}}));
    }
}
''', ts=r'''
function minimumScore(nums: number[], edges: number[][]): number {
  const n = nums.length, adj: number[][] = Array.from({ length: n }, () => []);
  for (const [a, b] of edges) { adj[a].push(b); adj[b].push(a); }
  const xr: number[] = nums.slice(), tin: number[] = new Array(n).fill(0), tout: number[] = new Array(n).fill(0);
  let clock = 0;
  const dfs = (v: number, p: number): void => {   // subtree XOR plus Euler tour times
    tin[v] = clock++;
    for (const w of adj[v]) if (w !== p) { dfs(w, v); xr[v] ^= xr[w]; }
    tout[v] = clock - 1;
  };
  dfs(0, -1);
  const total = xr[0];
  let best = Infinity;
  for (let i = 1; i < n; i++)                 // cut the edge above i ...
    for (let j = i + 1; j < n; j++) {         // ... and the edge above j
      let parts: number[];
      if (tin[i] <= tin[j] && tin[j] <= tout[i]) parts = [xr[j], xr[i] ^ xr[j], total ^ xr[i]];
      else if (tin[j] <= tin[i] && tin[i] <= tout[j]) parts = [xr[i], xr[j] ^ xr[i], total ^ xr[j]];
      else parts = [xr[i], xr[j], total ^ xr[i] ^ xr[j]];
      best = Math.min(best, Math.max(...parts) - Math.min(...parts));
    }
  return best;
}

console.log(minimumScore([1, 5, 5, 4, 11], [[0, 1], [1, 2], [1, 3], [3, 4]]));
console.log(minimumScore([5, 5, 2, 4, 4, 2], [[0, 1], [1, 2], [5, 2], [4, 3], [1, 3]]));
''')

# ---------------------------------------------------------------- practice
t.leet(543, 'e', 'p_diameter', title='Diameter of Binary Tree', url='https://leetcode.com/problems/diameter-of-binary-tree/', diff='Easy',
       statement='<p>Return the length of the longest path between any two nodes of a binary tree, counted in edges. The path may or may not pass through the root.</p>',
       example='root = [1,2,3,4,5]  →  3   (4 → 2 → 1 → 3)\nroot = [1,2]  →  1',
       hint='Every path bends at exactly one highest node. At that node it uses the height of the left side plus the height of the right side.',
       approach='<p>Write height(node) as the number of nodes on the longest way down. While computing it, also try left height + right height as a path that bends at this node, and keep the best. One pass over the tree.</p>',
       time='O(n)', space='O(h), the height of the tree')
t.leet(236, 'e', 'p_lca', title='Lowest Common Ancestor of a Binary Tree', url='https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-tree/', diff='Medium',
       statement='<p>Given a binary tree and two of its nodes p and q, return their lowest common ancestor: the deepest node that has both p and q below it. A node counts as being below itself.</p>',
       example='root = [3,5,1,6,2,0,8,null,null,7,4], p = 5, q = 1  →  3\nsame tree, p = 5, q = 4  →  5',
       hint='Ask each subtree whether it contains p or q. The first node that hears "yes" from both sides is the answer.',
       approach='<p>Recurse. If the node is empty, p or q, return it. Otherwise ask the left and right subtrees. If both return something, p and q are on different sides, so this node is the meeting point. Otherwise pass up whichever side found something. For many queries on one tree, use binary lifting from the lesson instead.</p>',
       time='O(n)', space='O(h)')
t.leet(337, 'm', 'p_robber', title='House Robber III', url='https://leetcode.com/problems/house-robber-iii/', diff='Medium',
       statement='<p>Houses form a binary tree. A thief cannot take from two houses joined directly by an edge. Return the most money the thief can take.</p>',
       example='root = [3,2,3,null,3,null,1]  →  7   (3 + 3 + 1)\nroot = [3,4,5,1,3,null,1]  →  9   (4 + 5)',
       hint='For every house keep two numbers: the best if you take it and the best if you skip it.',
       approach='<p>This is the take and skip tree DP from the lesson. take = value + skip(left) + skip(right). skip = best(left) + best(right), where best is the larger of take and skip. Return both numbers from each call, so every node is visited once.</p>',
       time='O(n)', space='O(h)')
t.leet(310, 'm', 'p_mht', title='Minimum Height Trees', url='https://leetcode.com/problems/minimum-height-trees/', diff='Medium',
       statement='<p>A tree has n nodes and n − 1 edges. Choosing any node as the root gives a rooted tree with some height. Return every root that gives the smallest height.</p>',
       example='n = 4, edges = [[1,0],[1,2],[1,3]]  →  [1]\nn = 6, edges = [[3,0],[3,1],[3,2],[3,4],[5,4]]  →  [3, 4]',
       hint='The best roots sit in the middle of the longest path, the diameter. Peel leaves layer by layer until one or two nodes remain.',
       approach='<p>Collect all leaves. Remove them together, which may turn their neighbours into new leaves. Repeat until at most two nodes are left. Those are the centres of the diameter, and they are the answer. Rerooting with the sum of heights works too, but peeling is simpler.</p>',
       time='O(n)', space='O(n)')
t.leet(1483, 'h', 'p_kth', title='Kth Ancestor of a Tree Node', url='https://leetcode.com/problems/kth-ancestor-of-a-tree-node/', diff='Hard',
       statement='<p>Build a class from parent[i], the parent of node i (the root has −1). getKthAncestor(node, k) returns the node k steps above, or −1 if there is none. Many queries follow.</p>',
       example='parent = [-1,0,0,1,1,2,2]\ngetKthAncestor(3, 1)  →  1\ngetKthAncestor(5, 2)  →  0\ngetKthAncestor(6, 3)  →  -1',
       hint='Write k in binary. Each 1 bit is one jump of a power of two.',
       approach='<p>Binary lifting. up[0] is the parent list, and up[j][v] = up[j−1][up[j−1][v]], with −1 staying −1. For a query, walk through the bits of k and take the jump up[j] for each bit that is 1. Building costs O(n log n), and each query costs O(log k).</p>',
       time='O(n log n) to build, O(log n) per query', space='O(n log n)')
t.leet(2858, 'h', 'p_reversals', title='Minimum Edge Reversals So Every Node Is Reachable', url='https://leetcode.com/problems/minimum-edge-reversals-so-every-node-is-reachable/', diff='Hard',
       statement='<p>A tree has its edges pointing one way each. For every node i, return how many edges must be reversed so that every node can be reached from i by following arrows.</p>',
       example='n = 4, edges = [[2,0],[2,1],[1,3]]  →  [1, 1, 0, 2]\nn = 3, edges = [[1,2],[2,0]]  →  [2, 0, 1]',
       hint='Solve it once for root 0. Moving the root across one edge changes the answer by exactly one.',
       approach='<p>Rerooting. Give each direction a cost: 0 with the arrow, 1 against it. A search from 0 adds up the cost for root 0. Moving the root from p to its child c only changes the edge between them: if it pointed p → c, it now needs reversing (+1), otherwise it no longer does (−1).</p>',
       time='O(n)', space='O(n)')
t.leet(2246, 'x', 'p_longest', title='Longest Path With Different Adjacent Characters', url='https://leetcode.com/problems/longest-path-with-different-adjacent-characters/', diff='Hard',
       statement='<p>A tree is given by parent[i], and node i has the letter s[i]. Return the number of nodes on the longest path where no two neighbouring nodes have the same letter.</p>',
       example='parent = [-1,0,0,1,1,2], s = "abacbe"  →  3\nparent = [-1,0,0,0], s = "aabc"  →  3',
       hint='This is the tree diameter with a rule that blocks some edges. At each node, join its two longest allowed arms.',
       approach='<p>For each node, compute the longest downward chain from each child. Ignore a child whose letter equals the node\'s letter. Keep the top two chains, update the answer with top1 + top2 + 1, and return top1 + 1 to the parent. One pass, like the diameter DP.</p>',
       time='O(n)', space='O(n)')
t.leet(2322, 'x', 'p_score', title='Minimum Score After Removals on a Tree', url='https://leetcode.com/problems/minimum-score-after-removals-on-a-tree/', diff='Hard',
       statement='<p>Each node of a tree has a value. Remove two edges to split the tree into three parts. The score is the largest part XOR minus the smallest part XOR. Return the smallest possible score.</p>',
       example='nums = [1,5,5,4,11], edges = [[0,1],[1,2],[1,3],[3,4]]  →  9\nnums = [5,5,2,4,4,2], edges = [[0,1],[1,2],[5,2],[4,3],[1,3]]  →  0',
       hint='Removing an edge cuts off a whole subtree. Euler tour times tell you in O(1) whether one cut subtree sits inside the other.',
       approach='<p>Root the tree at 0. Compute the XOR of every subtree and its tin and tout times. Each removed edge is named by its lower node. For a pair (i, j), if j is inside i\'s subtree the parts are xr[j], xr[i] ^ xr[j] and total ^ xr[i]. The other two cases are similar. Try all O(n²) pairs.</p>',
       time='O(n²)', space='O(n)')

# ---------------------------------------------------------------- page
PARTS = [
    dict(id='euler', emoji='⏱️', title='Euler tour: a whole subtree becomes one range', html='''
<p>Walk around a tree with a stopwatch. Every time you <b>enter</b> a node for the first time, write down the time. That is its <b>tin</b>. When you finish its whole subtree, note the last time used inside it. That is its <b>tout</b>. Now something lovely happens: all the nodes in the subtree of v have entry times between tin[v] and tout[v], with no gaps. A subtree has become a plain range of an array.</p>
<div class="viz" data-viz="pk" data-pk="tteuler"></div>
<div class="c3" data-k="euler" data-label="Entry and exit times, subtree sums and ancestor checks"></div>
<span class="eq">u is inside the subtree of v &nbsp;⇔&nbsp; tin[v] ≤ tin[u] ≤ tout[v]</span>
<div class="tip">Once subtrees are ranges, the segment tree and Fenwick tree from the previous chapter can answer "sum of a subtree" or "add to a whole subtree" in O(log n).</div>
'''),
    dict(id='lca', emoji='🪜', title='Lowest common ancestor with binary lifting', html='''
<p>Two cousins want to know their closest shared grandparent. In a tree, that is the <b>lowest common ancestor</b> (LCA): the deepest node that has both of them below it. Climbing one step at a time can take O(n) steps. <b>Binary lifting</b> stores, for every node, the ancestor 1, 2, 4, 8 … steps above it. Any climb of k steps is then a few jumps, one for each 1 in the binary form of k.</p>
<div class="viz" data-viz="pk" data-pk="ttlca"></div>
<div class="c3" data-k="lca" data-label="Binary lifting table, LCA and distance"></div>
<span class="eq">up[k][v] = up[k−1][ up[k−1][v] ] &nbsp;&nbsp;&nbsp; dist(a, b) = depth[a] + depth[b] − 2 × depth[lca(a, b)]</span>
<div class="tw"><table class="jt"><tr><th>Step</th><th>What happens</th></tr>
<tr><td>1. Level up</td><td>Lift the deeper node until both have the same depth.</td></tr>
<tr><td>2. Jump together</td><td>From the biggest jump down, jump both only if they still land on different nodes.</td></tr>
<tr><td>3. Last step</td><td>Their parent is the LCA.</td></tr></table></div>
<div class="exam">Building the table costs O(n log n). Each LCA query then costs O(log n). The Euler tour plus a sparse table gives O(1) queries, which is how many libraries do it.</div>
'''),
    dict(id='diameter', emoji='📏', title='Tree diameter: the longest road', html='''
<p>The <b>diameter</b> of a tree is the longest path between any two nodes. Think of a park with paths and no loops, and you want the longest walk possible. A neat trick finds it with two searches. Start anywhere and walk to the farthest node, a. That node is always one end of a longest path. Then walk from a to the node farthest from it, b. The path from a to b is a diameter.</p>
<div class="viz" data-viz="pk" data-pk="ttdiam"></div>
<div class="c3" data-k="diameter" data-label="Two breadth first searches find the diameter"></div>
<div class="tip">The second way is a tree DP: at every node, add the two deepest branches below it. That version also works with negative edge weights, where the two search trick fails.</div>
'''),
    dict(id='tree-dp', emoji='🎁', title='Dynamic programming on trees', html='''
<p>Houses on a street can be a tree too, like a village where each house is linked to the one that built it. A thief may not visit two houses that are linked directly. For each house we keep two answers: the best total if we <b>take</b> it, and the best if we <b>skip</b> it. Children are solved first, then the parent uses their answers. This bottom up pattern solves a huge family of tree problems.</p>
<div class="viz" data-viz="pk" data-pk="ttdp"></div>
<div class="c3" data-k="treedp" data-label="Take or skip each house, from the leaves up"></div>
<span class="eq">take[v] = val[v] + Σ skip[c] &nbsp;&nbsp;&nbsp; skip[v] = Σ max(take[c], skip[c])</span>
<div class="tip">The same shape solves the largest independent set, the smallest vertex cover, counting subtrees and much more. Only the two formulas change.</div>
'''),
    dict(id='reroot', emoji='🔄', title='Rerooting: an answer for every root', html='''
<p>Imagine choosing which house in a village should host a party, so that the total walking distance of all guests is as small as possible. Computing the total from each house separately costs O(n) per house, so O(n²) in all. <b>Rerooting</b> does it in O(n). First, one pass up the tree finds subtree sizes and the answer for root 0. Then one pass down moves the root across each edge. When the root moves from v to its child c, the size[c] nodes under c get one step closer and the other n − size[c] nodes get one step further.</p>
<div class="viz" data-viz="pk" data-pk="ttreroot"></div>
<div class="c3" data-k="reroot" data-label="Sum of distances from every node in two passes"></div>
<span class="eq">ans[c] = ans[v] − size[c] + (n − size[c])</span>
<div class="exam">This is LeetCode 834, Sum of Distances in Tree. Rerooting works whenever moving the root across one edge changes the answer in a way you can compute from both sides.</div>
'''),
    dict(id='centroid', emoji='🎯', title='The centroid and splitting a tree evenly', html='''
<p>The <b>centroid</b> is a node whose removal leaves pieces of at most n/2 nodes each. Every tree has one or two of them. Cutting at the centroid splits a tree as evenly as possible, like cutting a cake through its middle. <b>Centroid decomposition</b> cuts at the centroid, then again inside each piece, and so on. Each node sits in only O(log n) levels, which makes many path questions fast.</p>
<div class="viz" data-viz="pk" data-pk="ttcent"></div>
<div class="c3" data-k="centroid" data-label="Find the centroid from subtree sizes"></div>
<div class="tw"><table class="jt"><tr><th>Technique</th><th>Use it for</th><th>Cost</th></tr>
<tr><td>Euler tour + segment tree</td><td>subtree sums and updates</td><td>O(log n) each</td></tr>
<tr><td>Binary lifting</td><td>LCA, k-th ancestor, path distance</td><td>O(log n) each</td></tr>
<tr><td>Heavy light decomposition</td><td>sums and updates along a path</td><td>O(log² n) each</td></tr>
<tr><td>Centroid decomposition</td><td>counting paths with a property</td><td>O(n log n) total</td></tr></table></div>
<div class="exam"><b>Heavy light decomposition</b> picks, at every node, the child with the biggest subtree as its heavy child. Heavy edges join into chains, and any path from a node to the root crosses only O(log n) chains. Lay the chains out one after another and a segment tree handles each chain as a range.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay. Binary tree problems share one small helper that builds a tree from LeetCode\'s level order list.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Idea</th></tr>
<tr><td><a href="#lc543">543. Diameter of Binary Tree</a></td><td>Easy</td><td>two deepest branches</td></tr>
<tr><td><a href="#lc236">236. Lowest Common Ancestor of a Binary Tree</a></td><td>Easy</td><td>found on both sides</td></tr>
<tr><td><a href="#lc337">337. House Robber III</a></td><td>Medium</td><td>take or skip</td></tr>
<tr><td><a href="#lc310">310. Minimum Height Trees</a></td><td>Medium</td><td>peel leaves to the centre</td></tr>
<tr><td><a href="#lc1483">1483. Kth Ancestor of a Tree Node</a></td><td>Hard</td><td>binary lifting</td></tr>
<tr><td><a href="#lc2858">2858. Minimum Edge Reversals So Every Node Is Reachable</a></td><td>Hard</td><td>rerooting</td></tr>
<tr><td><a href="#lc2246">2246. Longest Path With Different Adjacent Characters</a></td><td>Expert</td><td>diameter with a rule</td></tr>
<tr><td><a href="#lc2322">2322. Minimum Score After Removals on a Tree</a></td><td>Expert</td><td>Euler tour and subtree XOR</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));
  const PAR = '-1, 0, 0, 1, 1, 2, 4, 4, 5';

  /* parent list: the root has -1, every other node's parent has a smaller number */
  const parseTree = s => {
    const p = PK.parseList(s);
    if (!p || p.length < 2 || p.length > 12 || p[0] !== -1) return null;
    for (let i = 1; i < p.length; i++) if (!Number.isInteger(p[i]) || p[i] < 0 || p[i] >= i) return null;
    return p;
  };
  const treeMsg = 'Give 2 to 12 parents. Node 0 is the root with -1, and every other parent must be a smaller node number.';
  const randTree = () => { const n = rnd(6, 10), p = [-1]; for (let i = 1; i < n; i++) p.push(rnd(Math.max(0, i - 4), i - 1)); return p.join(', '); };
  const kidsOf = p => { const k = p.map(() => []); p.forEach((q, i) => { if (q >= 0) k[q].push(i); }); return k; };

  /* lay the tree out: leaves spread evenly, parents centred over their children */
  const layout = (p, w0 = 440) => {
    const kids = kidsOf(p), pos = {};
    let leaf = 0, maxd = 0;
    const walk = (v, d) => { maxd = Math.max(maxd, d); if (!kids[v].length) { pos[v] = [leaf++, d]; return; } kids[v].forEach(c => walk(c, d + 1)); const xs = kids[v].map(c => pos[c][0]); pos[v] = [(xs[0] + xs[xs.length - 1]) / 2, d]; };
    walk(0, 0);
    const w = Math.max(w0, leaf * 50 + 20), h = 66 + maxd * 64;
    const nodes = p.map((_, v) => [v, Math.round(leaf > 1 ? 24 + pos[v][0] * (w - 48) / (leaf - 1) : w / 2), 22 + pos[v][1] * 64]);
    const edges = p.map((q, v) => q >= 0 ? [q, v] : null).filter(Boolean);
    return { w, h, nodes, edges, kids };
  };
  const tree = (L, label, ncls = {}, tag = {}, ecls = {}) => ({ t: 'graph', label, w: L.w, h: L.h, nodes: L.nodes, edges: L.edges, ncls, tag, ecls });

  /* ---------- Euler tour ---------- */
  D.tteuler = el => PK.widget(el, {
    title: 'Walk the tree with a stopwatch', sub: 'tin is the time you enter a node. tout is the last time used inside its subtree. Pick a node to see its subtree as one range.',
    inputs: [{ k: 'p', label: 'Parents', type: 'text', val: PAR, w: 200 }, { k: 'v', label: 'Subtree of', type: 'num', val: 1, min: 0, max: 11 }],
    random: () => { const p = randTree(); return { p, v: rnd(0, p.split(',').length - 1) }; },
    check: v => { const p = parseTree(v.p); return !p ? treeMsg : (v.v >= 0 && v.v < p.length ? '' : `Pick a node from 0 to ${p.length - 1}.`); },
    frames: ({ p, v }) => {
      const par = parseTree(p), L = layout(par), n = par.length, tin = {}, tout = {}, order = [], F = [], q = Number(v);
      const tags = () => Object.fromEntries(par.map((_, x) => [x, x in tout ? `${tin[x]}..${tout[x]}` : x in tin ? `in ${tin[x]}` : '']));
      const pic = (nc, rc = {}) => [tree(L, 'Tree with entry and exit times', nc, tags()), { t: 'row', label: 'Visiting order (position = tin)', cells: order.slice(), cls: rc }];
      F.push({ mood: 'think', msg: 'The clock starts at 0. We will visit children from left to right.', vars: { clock: 0 }, layers: pic({}) });
      const dfs = x => {
        tin[x] = order.length; order.push(x);
        F.push({ mood: 'work', msg: `Enter ${x} at time ${tin[x]}.`, vars: { clock: order.length }, layers: pic({ [x]: 'look' }, { [tin[x]]: 'look' }) });
        L.kids[x].forEach(dfs);
        tout[x] = order.length - 1;
        if (L.kids[x].length) F.push({ mood: 'happy', msg: `Leave ${x}. Its whole subtree used times ${tin[x]} to ${tout[x]}.`, vars: { clock: order.length }, layers: pic({ [x]: 'yes' }) });
        else tout[x] = tin[x];
      };
      dfs(0);
      const sub = Object.fromEntries(order.slice(tin[q], tout[q] + 1).map(x => [x, 'win']));
      const rc = {}; for (let i = tin[q]; i <= tout[q]; i++) rc[i] = 'win';
      F.push({ mood: 'wow', fx: 'rain', msg: `The subtree of ${q} is exactly positions <b>${tin[q]} to ${tout[q]}</b> of the visiting order: ${order.slice(tin[q], tout[q] + 1).join(', ')}. ${tout[q] - tin[q] + 1} node${tout[q] === tin[q] ? '' : 's'}, no gaps.`, vars: { tin: tin[q], tout: tout[q], size: tout[q] - tin[q] + 1 }, layers: pic(sub, rc) });
      return F;
    }
  });

  /* ---------- LCA with binary lifting ---------- */
  D.ttlca = el => PK.widget(el, {
    title: 'Climb with jumps of 1, 2, 4, 8', sub: 'Lift the deeper node to the same depth, then jump both together while they stay apart. Their parent is the answer.',
    inputs: [{ k: 'p', label: 'Parents', type: 'text', val: PAR, w: 200 }, { k: 'a', label: 'a', type: 'num', val: 6, min: 0, max: 11 }, { k: 'b', label: 'b', type: 'num', val: 8, min: 0, max: 11 }],
    random: () => { const p = randTree(), n = p.split(',').length; return { p, a: rnd(0, n - 1), b: rnd(0, n - 1) }; },
    check: v => { const p = parseTree(v.p); return !p ? treeMsg : (v.a >= 0 && v.a < p.length && v.b >= 0 && v.b < p.length ? '' : `Pick a and b from 0 to ${p.length - 1}.`); },
    frames: ({ p, a, b }) => {
      const par = parseTree(p), L = layout(par), n = par.length, F = [], LOG = 4;
      const depth = par.map(() => 0); for (let v = 1; v < n; v++) depth[v] = depth[par[v]] + 1;
      const up = [par.map((q, v) => (q < 0 ? v : q))];
      for (let k = 1; k < LOG; k++) up.push(up[k - 1].map(x => up[k - 1][x]));
      const dtag = Object.fromEntries(par.map((_, v) => [v, 'd' + depth[v]]));
      const pic = nc => [tree(L, 'Tree with depths', nc, dtag), { t: 'grid', label: 'Jump table up[k][v]: the node 2<sup>k</sup> steps above v', rows: up.map(r => r.slice()), rlab: up.map((_, k) => '2^' + k), clab: par.map((_, v) => v) }];
      let x = Number(a), y = Number(b);
      F.push({ mood: 'think', msg: `Find the meeting point of ${x} (depth ${depth[x]}) and ${y} (depth ${depth[y]}).`, vars: { a: x, b: y }, layers: pic({ [x]: 'look', [y]: 'look' }) });
      if (depth[x] < depth[y]) [x, y] = [y, x];
      let diff = depth[x] - depth[y];
      if (diff) F.push({ mood: 'think', msg: `${x} is ${diff} level${diff > 1 ? 's' : ''} deeper. In binary ${diff} is ${diff.toString(2)}, so we jump ${[0, 1, 2, 3].filter(k => (diff >> k) & 1).map(k => 2 ** k).join(' + ')}.`, vars: { a: x, b: y }, layers: pic({ [x]: 'look', [y]: 'look' }) });
      for (let k = 0; k < LOG; k++) if ((diff >> k) & 1) {
        const from = x; x = up[k][x];
        F.push({ mood: 'work', msg: `Jump ${2 ** k} up from ${from} to ${x}.`, vars: { a: x, b: y }, layers: pic({ [from]: 'mv', [x]: 'look', [y]: 'look' }) });
      }
      if (x === y) {
        F.push({ mood: 'wow', fx: 'rain', msg: `They landed on the same node, so the LCA is <b>${x}</b>. Distance ${depth[a] + depth[b] - 2 * depth[x]}.`, vars: { lca: x }, layers: pic({ [x]: 'win' }) });
        return F;
      }
      for (let k = LOG - 1; k >= 0; k--) {
        if (up[k][x] !== up[k][y]) {
          F.push({ mood: 'work', msg: `Jump ${2 ** k}: ${x} goes to ${up[k][x]} and ${y} goes to ${up[k][y]}. Still different, so take the jump.`, vars: { a: up[k][x], b: up[k][y] }, layers: pic({ [x]: 'mv', [y]: 'mv', [up[k][x]]: 'look', [up[k][y]]: 'look' }) });
          x = up[k][x]; y = up[k][y];
        } else if (2 ** k <= depth[x]) {
          F.push({ mood: 'look', msg: `Jump ${2 ** k} would land both on ${up[k][x]}. That might overshoot, so skip it.`, vars: { a: x, b: y }, layers: pic({ [x]: 'look', [y]: 'look', [up[k][x]]: 'no' }) });
        }
      }
      const m = up[0][x];
      F.push({ mood: 'wow', fx: 'rain', msg: `One more step: the parent of ${x} and ${y} is <b>${m}</b>, the lowest common ancestor. Distance ${depth[a] + depth[b] - 2 * depth[m]}.`, vars: { lca: m }, layers: pic({ [m]: 'win', [x]: 'yes', [y]: 'yes' }) });
      return F;
    }
  });

  /* ---------- diameter with two searches ---------- */
  D.ttdiam = el => PK.widget(el, {
    title: 'Two searches find the longest road', sub: 'Search from node 0 and walk to the farthest node a. Search again from a. The farthest node b gives the diameter.',
    inputs: [{ k: 'p', label: 'Parents', type: 'text', val: PAR, w: 200 }],
    random: () => ({ p: randTree() }),
    check: v => (parseTree(v.p) ? '' : treeMsg),
    frames: ({ p }) => {
      const par = parseTree(p), L = layout(par), n = par.length, F = [];
      const adj = par.map(() => []); par.forEach((q, v) => { if (q >= 0) { adj[q].push(v); adj[v].push(q); } });
      const bfs = s => { const d = new Array(n).fill(-1), came = new Array(n).fill(-1), q = [s]; d[s] = 0; let far = s; for (let i = 0; i < q.length; i++) { const v = q[i]; if (d[v] > d[far]) far = v; for (const w of adj[v]) if (d[w] < 0) { d[w] = d[v] + 1; came[w] = v; q.push(w); } } return { d, came, far }; };
      const pic = (nc, d, ec = {}) => [tree(L, 'Distances from the start of the search', nc, d ? Object.fromEntries(d.map((x, v) => [v, 'd' + x])) : {}, ec)];
      F.push({ mood: 'think', msg: 'Start anywhere. We start from node 0.', vars: {}, layers: pic({ 0: 'look' }) });
      const r1 = bfs(0);
      F.push({ mood: 'work', msg: `First search from 0. The farthest node is <b>${r1.far}</b>, ${r1.d[r1.far]} step${r1.d[r1.far] === 1 ? '' : 's'} away. It must be one end of a longest path.`, vars: { a: r1.far }, layers: pic({ 0: 'look', [r1.far]: 'yes' }, r1.d) });
      const r2 = bfs(r1.far), path = [r2.far];
      while (path[path.length - 1] !== r1.far) path.push(r2.came[path[path.length - 1]]);
      F.push({ mood: 'work', msg: `Second search from ${r1.far}. The farthest node is <b>${r2.far}</b>, ${r2.d[r2.far]} step${r2.d[r2.far] === 1 ? '' : 's'} away.`, vars: { a: r1.far, b: r2.far }, layers: pic({ [r1.far]: 'look', [r2.far]: 'yes' }, r2.d) });
      const ec = {}; for (let i = 0; i + 1 < path.length; i++) ec[path[i] + '-' + path[i + 1]] = 'yes';
      F.push({ mood: 'wow', fx: 'rain', msg: `The diameter is <b>${r2.d[r2.far]}</b> edges: ${path.join(' → ')}. No two nodes are farther apart.`, vars: { diameter: r2.d[r2.far] }, layers: pic(Object.fromEntries(path.map(v => [v, 'win'])), null, ec) });
      return F;
    }
  });

  /* ---------- take or skip tree DP ---------- */
  D.ttdp = el => PK.widget(el, {
    title: 'Take or skip each house', sub: 'Linked houses cannot both be taken. Each house keeps two answers, t for take and s for skip, built from its children first.',
    inputs: [{ k: 'p', label: 'Parents', type: 'text', val: PAR, w: 200 }, { k: 'g', label: 'Gifts', type: 'list', val: '5, 3, 8, 1, 4, 2, 6, 7, 9', w: 170 }],
    random: () => { const p = randTree(), n = p.split(',').length; return { p, g: Array.from({ length: n }, () => rnd(1, 9)) }; },
    check: v => { const p = parseTree(v.p), g = PK.parseList(v.g); if (!p) return treeMsg; return g && g.length === p.length && g.every(x => x >= 0 && x <= 99) ? '' : `Give ${p.length} gifts, one per house, from 0 to 99.`; },
    frames: ({ p, g }) => {
      const par = parseTree(p), val = PK.parseList(g), L = layout(par), n = par.length, F = [], take = {}, skip = {};
      const tags = () => Object.fromEntries(par.map((_, v) => [v, v in take ? `t${take[v]} s${skip[v]}` : '🎁' + val[v]]));
      const pic = nc => [tree(L, 'Houses, with gifts or with take and skip totals', nc, tags())];
      F.push({ mood: 'think', msg: 'Solve the leaves first. A leaf taken gives its gift, a leaf skipped gives 0.', vars: {}, layers: pic({}) });
      const dfs = v => {
        L.kids[v].forEach(dfs);
        take[v] = val[v] + L.kids[v].reduce((s, c) => s + skip[c], 0);
        skip[v] = L.kids[v].reduce((s, c) => s + Math.max(take[c], skip[c]), 0);
        const kc = Object.fromEntries(L.kids[v].map(c => [c, 'look']));
        F.push({ mood: 'work', msg: L.kids[v].length ? `House ${v}: take = ${val[v]} + skips of children = ${take[v]}. skip = best of each child = ${skip[v]}.` : `Leaf ${v}: take ${take[v]}, skip 0.`, vars: { take: take[v], skip: skip[v] }, layers: pic(Object.assign(kc, { [v]: 'yes' })) });
      };
      dfs(0);
      const chosen = {}, pick = (v, canTake) => { const t = canTake && take[v] >= skip[v]; if (t) chosen[v] = 'win'; L.kids[v].forEach(c => pick(c, !t)); };
      pick(0, true);
      const best = Math.max(take[0], skip[0]);
      F.push({ mood: 'wow', fx: 'rain', msg: `Best total: <b>${best}</b>, from houses ${Object.keys(chosen).join(', ')}. No two of them are linked.`, vars: { best }, layers: pic(chosen) });
      return F;
    }
  });

  /* ---------- rerooting ---------- */
  D.ttreroot = el => PK.widget(el, {
    title: 'Move the party, one edge at a time', sub: 'First pass: sizes and the total distance from node 0. Second pass: moving the root to child c makes size[c] guests closer and the rest further.',
    inputs: [{ k: 'p', label: 'Parents', type: 'text', val: PAR, w: 200 }],
    random: () => ({ p: randTree() }),
    check: v => (parseTree(v.p) ? '' : treeMsg),
    frames: ({ p }) => {
      const par = parseTree(p), L = layout(par), n = par.length, F = [], size = new Array(n).fill(1), down = new Array(n).fill(0), ans = {};
      const up = v => { L.kids[v].forEach(c => { up(c); size[v] += size[c]; down[v] += down[c] + size[c]; }); };
      up(0);
      const pic = (nc, tg) => [tree(L, 'Each node with its subtree size or its total distance', nc, tg)];
      F.push({ mood: 'work', msg: `Pass up: count the nodes under each node. The total distance from root 0 is <b>${down[0]}</b>.`, vars: { 'from 0': down[0] }, layers: pic({ 0: 'yes' }, Object.fromEntries(size.map((s, v) => [v, 'size ' + s]))) });
      ans[0] = down[0];
      const tg = () => Object.fromEntries(par.map((_, v) => [v, v in ans ? 'Σ' + ans[v] : '']));
      const dn = v => L.kids[v].forEach(c => {
        ans[c] = ans[v] - size[c] + (n - size[c]);
        F.push({ mood: 'work', msg: `Move from ${v} to ${c}: ${size[c]} node${size[c] > 1 ? 's' : ''} get 1 closer, ${n - size[c]} get 1 further. ${ans[v]} − ${size[c]} + ${n - size[c]} = <b>${ans[c]}</b>.`, vars: { total: ans[c] }, layers: pic({ [v]: 'look', [c]: 'yes' }, tg()) });
        dn(c);
      });
      dn(0);
      let best = 0; for (let v = 1; v < n; v++) if (ans[v] < ans[best]) best = v;
      F.push({ mood: 'wow', fx: 'rain', msg: `Every node has its total in O(n). The best party house is <b>${best}</b>, with a total walk of ${ans[best]}.`, vars: { best, total: ans[best] }, layers: pic({ [best]: 'win' }, tg()) });
      return F;
    }
  });

  /* ---------- centroid ---------- */
  D.ttcent = el => PK.widget(el, {
    title: 'Find the middle of the tree', sub: 'Remove a node and look at the pieces left behind. The centroid leaves no piece bigger than half the tree.',
    inputs: [{ k: 'p', label: 'Parents', type: 'text', val: PAR, w: 200 }],
    random: () => ({ p: randTree() }),
    check: v => (parseTree(v.p) ? '' : treeMsg),
    frames: ({ p }) => {
      const par = parseTree(p), L = layout(par), n = par.length, F = [], size = new Array(n).fill(1);
      const cnt = v => L.kids[v].forEach(c => { cnt(c); size[v] += size[c]; });
      cnt(0);
      const big = {};
      const pic = (nc, tg) => [tree(L, `A tree of ${n} nodes, half is ${Math.floor(n / 2)}`, nc, tg)];
      F.push({ mood: 'think', msg: `Count the nodes under each node first.`, vars: { n }, layers: pic({}, Object.fromEntries(size.map((s, v) => [v, 'size ' + s]))) });
      const cents = [];
      for (let v = 0; v < n; v++) {
        const pieces = L.kids[v].map(c => size[c]); if (v) pieces.push(n - size[v]);
        big[v] = Math.max(...pieces);
        const ok = big[v] <= Math.floor(n / 2); if (ok) cents.push(v);
        if (L.kids[v].length || v === 0) F.push({ mood: ok ? 'happy' : 'look', msg: `Remove ${v}: pieces ${pieces.join(', ')}. The biggest is ${big[v]}${ok ? `, at most ${Math.floor(n / 2)}, so ${v} is a centroid` : `, more than ${Math.floor(n / 2)}`}.`, vars: { biggest: big[v] }, layers: pic({ [v]: ok ? 'yes' : 'no' }, Object.fromEntries(Object.entries(big).map(([k, b]) => [k, 'max ' + b]))) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Centroid${cents.length > 1 ? 's' : ''}: <b>${cents.join(' and ')}</b>. Leaves always leave one big piece, so we only had to check inner nodes.`, vars: { centroid: cents.join(', ') }, layers: pic(Object.fromEntries(cents.map(c => [c, 'win'])), Object.fromEntries(Object.entries(big).map(([k, b]) => [k, 'max ' + b]))) });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Turn trees into ranges, jumps and two-pass answers',
    'panels': [
        {'s': [['e', '⏱️'], ['t', 'tin..tout', {'b': 1}]], 'h': 'Euler tour', 't': 'Subtree = range.', 'more': 'Then use a segment tree.'},
        {'s': [['e', '🪜'], ['t', '1, 2, 4, 8', {'b': 1}]], 'h': 'Binary lifting', 't': 'LCA in O(log n).', 'more': 'Jumps of powers of two.'},
        {'s': [['e', '📏'], ['t', '2 × BFS', {'b': 1}]], 'h': 'Diameter', 't': 'Farthest, then farthest again.', 'more': 'Or two deepest branches.'},
        {'s': [['e', '🔄'], ['t', 'up + down', {'b': 1}]], 'h': 'Rerooting', 't': 'Every root in O(n).', 'more': 'Move one edge at a time.'},
    ],
    'remember': 'Most hard tree problems become easy with one of four tools: Euler tour ranges, binary lifting jumps, a bottom up DP, or a second pass that reroots.',
}

REAL = [
    ['🧬', 'Family trees and evolution', 'Finding the most recent common ancestor of two species in a tree of life is an LCA question, asked millions of times in biology software.'],
    ['🗂️', 'File systems and org charts', 'The total size of a folder, or the head count under a manager, is a subtree sum. Euler tour times make it a range sum.'],
    ['🌐', 'Network design', 'Placing a server where the total distance to every office is smallest uses rerooting, and finding the slowest link path uses the diameter.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to tree techniques. You already know how to walk a tree. Now you will learn the tools that make hard tree questions quick: Euler tour times that turn subtrees into ranges, binary lifting for common ancestors, the diameter, dynamic programming on trees, rerooting and the centroid.'},
    {'id': 'euler', 'h': 'Euler tour', 'en': 'Record the time you enter each node and the last time used inside its subtree. Then every subtree is one unbroken range of entry times, and one node is inside another\'s subtree exactly when its entry time falls in that range.'},
    {'id': 'lca', 'h': 'Binary lifting', 'en': 'Store the ancestor one, two, four and eight steps above every node. To find the lowest common ancestor, lift the deeper node to the same depth, jump both together while they stay apart, and take one final step.'},
    {'id': 'diameter', 'h': 'Diameter', 'en': 'The diameter is the longest path in a tree. Search from any node to the farthest node, then search from there to the farthest node again. Those two ends give the diameter.'},
    {'id': 'tree-dp', 'h': 'Tree DP', 'en': 'Solve the children first, then combine their answers at the parent. For the thief problem each house keeps a take total and a skip total, and the root gives the final answer.'},
    {'id': 'reroot', 'h': 'Rerooting', 'en': 'Compute the answer for one root, then move the root across each edge and fix the answer with a small formula. This gives an answer for every node in linear time.'},
    {'id': 'centroid', 'h': 'Centroid', 'en': 'The centroid is a node whose removal leaves pieces of at most half the tree. Cutting there again and again gives centroid decomposition, and heavy light decomposition splits paths into a few chains.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode problems, from the diameter of a binary tree to the minimum score after removals. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each tree problem, ask which tool fits: a range from the Euler tour, jumps up the tree, a bottom up DP, or a second pass that moves the root.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'In an Euler tour, what does tin[v] record?', 'o': ['The value of v', 'The time we first enter v', 'The number of children of v', 'The depth of v'], 'a': 1, 'hint': 'Think of the stopwatch.', 'why': 'tin is the entry time. All of v\'s subtree is visited between tin[v] and tout[v].'},
    {'lv': 'e', 'q': 'What is the lowest common ancestor of two nodes?', 'o': ['The root', 'The deepest node that has both of them below it', 'Their smaller number', 'The node between them in an array'], 'a': 1, 'hint': 'The closest shared grandparent.', 'why': 'Every other common ancestor is above the LCA.'},
    {'lv': 'e', 'q': 'What is the diameter of a tree?', 'o': ['The number of nodes', 'The longest path between any two nodes', 'The height from the root', 'The widest level'], 'a': 1, 'hint': 'The longest walk in the park.', 'why': 'The diameter does not need to pass through the root.'},
    {'lv': 'e', 'q': 'In a tree DP, which nodes are solved first?', 'o': ['The root', 'The children, before their parents', 'Random nodes', 'The deepest level only'], 'a': 1, 'hint': 'Parents use their children\'s answers.', 'why': 'A post order walk finishes every child before its parent.'},
    {'lv': 'm', 'q': 'tin[4] = 3 and tout[4] = 5. Is the node with tin 6 inside the subtree of 4?', 'o': ['Yes', 'No', 'Only if it is a leaf', 'Cannot tell'], 'a': 1, 'hint': 'Is 6 between 3 and 5?', 'why': '6 is outside 3..5, so that node is not under 4.'},
    {'lv': 'm', 'q': 'With binary lifting, how many jumps lift a node 13 levels?', 'o': ['13', '3', '4', '1'], 'a': 1, 'hint': '13 = 8 + 4 + 1.', 'why': '13 is 1101 in binary, which has three 1 bits, so three jumps.'},
    {'lv': 'm', 'q': 'How do you find the diameter with breadth first search?', 'o': ['One search from the root', 'Search from any node to the farthest a, then from a to the farthest b', 'Search from every node', 'Sort the edges'], 'a': 1, 'hint': 'Two searches.', 'why': 'The farthest node from anywhere is an end of some diameter.'},
    {'lv': 'm', 'q': 'For House Robber III, what is take[v]?', 'o': ['val[v] + Σ take[c]', 'val[v] + Σ skip[c]', 'Σ max(take[c], skip[c])', 'max(take, skip)'], 'a': 1, 'hint': 'If v is taken, its children must be skipped.', 'why': 'Taking v forbids taking any of its direct children.'},
    {'lv': 'h', 'q': 'Rerooting from v to its child c for the sum of distances. What is ans[c]?', 'o': ['ans[v] + size[c]', 'ans[v] − size[c] + (n − size[c])', 'ans[v] − 1', 'n − ans[v]'], 'a': 1, 'hint': 'Some nodes get closer, the others further.', 'why': 'size[c] nodes move 1 closer and n − size[c] nodes move 1 further.'},
    {'lv': 'h', 'q': 'What is true about a centroid of a tree with n nodes?', 'o': ['It is always the root', 'Removing it leaves pieces of at most n/2 nodes', 'It is a leaf', 'It has the most children'], 'a': 1, 'hint': 'It is the middle of the tree.', 'why': 'That is its definition, and every tree has one or two centroids.'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'depth = [0, 1, 1, 2, 2]\na, b, m = 3, 2, 0\nprint(depth[a] + depth[b] - 2 * depth[m])', 'o': ['1', '3', '2', '5'], 'a': 1, 'hint': 'Use the distance formula.', 'why': '2 + 1 − 0 = 3 edges between nodes 3 and 2 through 0.'},
    {'lv': 'h', 'q': 'Why must the diameter tree DP be used when edges can have negative weights?', 'o': ['It is shorter', 'The two search trick relies on all weights being non-negative', 'Breadth first search cannot handle weights at all', 'There is no reason'], 'a': 1, 'hint': 'The proof that the farthest node is an end uses non-negative lengths.', 'why': 'With negative weights the farthest node from a random start may not be an end of the diameter.'},
    {'lv': 'x', 'q': 'What does heavy light decomposition guarantee?', 'o': ['Every path is one chain', 'Any path to the root crosses only O(log n) chains', 'The tree becomes balanced', 'All chains have the same length'], 'a': 1, 'hint': 'Each light edge at least halves the subtree size.', 'why': 'Following a light edge upward at least doubles the subtree size, so there are at most log₂ n light edges on a path.'},
    {'lv': 'x', 'q': 'How deep is the recursion of centroid decomposition?', 'o': ['O(n)', 'O(log n)', 'O(1)', 'O(√n)'], 'a': 1, 'hint': 'Each piece is at most half the size.', 'why': 'Every level at least halves the piece size, so there are at most log₂ n levels.'},
    {'lv': 'x', 'q': 'Which pair gives O(1) LCA queries after O(n log n) work?', 'o': ['Two breadth first searches', 'Euler tour plus a sparse table for range minimum', 'A heap', 'Union find'], 'a': 1, 'hint': 'The LCA is the shallowest node visited between the two in the full Euler tour.', 'why': 'Writing down each node every time it is visited, the LCA is the minimum depth in that stretch, which a sparse table finds in O(1).'},
    {'lv': 'x', 'q': 'In LeetCode 2322, why are Euler tour times useful?', 'o': ['They sort the values', 'They tell in O(1) whether one cut subtree is inside another', 'They find the diameter', 'They are not needed'], 'a': 1, 'hint': 'Three parts depend on how the two cut subtrees sit.', 'why': 'If one subtree is inside the other, the XOR of the middle part is xr[i] ^ xr[j], otherwise the parts are separate.'},
]

CALC = [
    {'lv': 'e', 'q': 'The tree 0 → 1, 2 and 1 → 3, 4 is visited with children left to right. What is tin[2]?', 'ans': '4', 'hint': 'Visiting order: 0, 1, 3, 4, 2.', 'steps': ['0 at 0, 1 at 1, 3 at 2, 4 at 3, then 2 at 4.']},
    {'lv': 'e', 'q': 'depth[a] = 4, depth[b] = 3 and depth[lca] = 1. How many edges are between a and b?', 'ans': '5', 'hint': 'depth[a] + depth[b] − 2 × depth[lca].', 'steps': ['<span class="eq">4 + 3 − 2 × 1 = 5</span>']},
    {'lv': 'm', 'q': 'Using binary lifting, how many jumps lift a node 22 levels?', 'ans': '3', 'hint': 'Count the 1 bits of 22.', 'steps': ['22 = 16 + 4 + 2, which is 10110 in binary.', 'Three 1 bits, so three jumps.']},
    {'lv': 'm', 'q': 'A leaf has the gift 7 and no children. What are take and skip for it?', 'ans': '7 and 0', 'hint': 'No children to add.', 'steps': ['take = 7 + 0 = 7', 'skip = 0']},
    {'lv': 'h', 'q': 'n = 9, ans[v] = 17, size[c] = 5 for a child c of v. What is ans[c]?', 'ans': '16', 'hint': 'ans[v] − size[c] + (n − size[c]).', 'steps': ['<span class="eq">17 − 5 + (9 − 5) = 16</span>']},
    {'lv': 'h', 'q': 'A tree has 1,000,000 nodes. How many levels does the binary lifting table need?', 'ans': '20', 'hint': 'Jumps of 1 up to 2^19.', 'steps': ['The deepest climb is at most 999,999 steps.', '<span class="eq">2<sup>20</sup> = 1,048,576 &gt; 999,999, so levels 2<sup>0</sup> to 2<sup>19</sup>: 20 rows</span>']},
    {'lv': 'x', 'q': 'A star has one centre and 10 leaves. What is the biggest piece after removing the centre, and after removing a leaf?', 'ans': '1 and 10', 'hint': 'n = 11.', 'steps': ['Removing the centre leaves 10 pieces of 1.', 'Removing a leaf leaves one piece of 10. Only the centre is a centroid.']},
    {'lv': 'x', 'q': 'A tree of 1,024 nodes undergoes centroid decomposition. At most how many levels can it have?', 'ans': '11', 'hint': 'Each level at most halves the piece.', 'steps': ['Piece sizes at most 1024, 512, 256, … , 1.', '<span class="eq">log₂ 1024 + 1 = 11 levels</span>']},
]

TALK = {
    'euler': 'Picture walking around a tree with a stopwatch. Each time you step onto a node for the first time, you write down the time. That number is the node\'s entry time, called tin. When you finish visiting everything below a node, you write down the last time used inside it. That is its exit time, called tout. Here is the lovely part. Every node below v was entered after v and before you left v\'s subtree. So all of v\'s subtree sits in one unbroken stretch of the visiting order, from tin of v to tout of v. A tree question about a subtree turns into an array question about a range. That means the segment tree and Fenwick tree from the last chapter can add to a whole subtree or sum it in log n time. The same times also tell you in one comparison whether one node lives under another.',
    'lca': 'Two cousins want to know their closest shared grandparent. In a tree, that is the lowest common ancestor. You could climb one step at a time, but in a tall tree that is slow. Binary lifting prepares a jump table. For every node, it stores the node one step up, two steps up, four steps up, eight steps up and so on. The table builds itself, because two jumps of four make one jump of eight. To answer a question, first lift the deeper node until both are at the same depth, using the binary digits of the difference. If they meet, done. Otherwise, try jumps from biggest to smallest, and jump both only when they would still land on different nodes. At the end, their parent is the answer. In the animation, follow nodes six and eight as they climb toward node zero.',
    'diameter': 'The diameter of a tree is the longest path between any two of its nodes. Think of a park with winding paths and no loops, and you want the longest walk you can take. There is a neat trick. Start at any node and find the node farthest from it with a breadth first search. Call it a. It turns out a is always one end of some longest path. Now search again, starting from a, and find the node farthest from a. Call it b. The path from a to b is a diameter. Two searches, so linear time. There is also a dynamic programming way: at every node, add the two deepest branches hanging below it, and keep the best. That way also works with negative edge weights, where the two search trick can fail. The animation colours the final path green.',
    'tree-dp': 'Many tree problems are solved bottom up. A child does not care about its parent, so we first solve every child, then let the parent combine their answers. Here is a classic. A village of houses is shaped like a tree, and a thief may not rob two houses linked by a direct path. For each house we keep two numbers. Take is the best total if we rob this house, so its children must be skipped. Skip is the best total if we leave this house, so each child may choose whichever of its own two numbers is bigger. Leaves are easy: take is the gift, and skip is zero. The answer is the bigger number at the root. The same pattern counts subtrees, finds the largest independent set, the smallest vertex cover and much more. Only the two little formulas change.',
    'reroot': 'Sometimes we need an answer for every possible root, not just one. Say we want to host a party in the house where the total walking distance of all guests is smallest. Doing a fresh search from every house costs n squared. Rerooting does it in two passes. The first pass goes up from the leaves and counts how many nodes sit under each node. It also finds the total distance for root zero. The second pass moves the root down one edge at a time. When the root moves from v to a child c, all the nodes under c get one step closer, and all the other nodes get one step further. So the new total is the old total, minus the size of c, plus n minus the size of c. One small formula per edge gives every answer in linear time.',
    'centroid': 'The centroid of a tree is a node in its middle. If you remove it, every piece left behind has at most half of the nodes. Every tree has one or two centroids. To find one, count the nodes under each node, then check each node: its pieces are its children\'s subtrees plus everything above it. Centroid decomposition cuts the tree at its centroid, then cuts each piece at its own centroid, and keeps going. Because every cut at least halves the pieces, there are only about log n levels, which makes counting paths with some property fast. A cousin of this idea is heavy light decomposition. It follows the child with the biggest subtree to form long chains, so any path crosses only a few chains, and a segment tree handles each chain. In the animation, node one is the centroid.',
    'leetcode': 'Here are eight LeetCode problems that use this chapter\'s tools. The easy ones are the diameter of a binary tree, using the two deepest branches at each node, and the lowest common ancestor of a binary tree, found where both sides report a hit. The medium ones are house robber three, the take and skip DP, and minimum height trees, where peeling leaves layer by layer leaves the centre of the diameter. The hard ones are the k th ancestor of a tree node, which is binary lifting, and minimum edge reversals, which is rerooting with a plus or minus one per edge. The expert ones are the longest path with different neighbouring letters, a diameter with a rule, and the minimum score after removing two edges, which uses Euler tour times and subtree XOR. Every solution comes in four languages with line by line replay.',
}

T = t.finish({
    'slug': 'tree-techniques', 'title': 'Tree Techniques', 'short': 'Tree techniques', 'emoji': '🌿', 'topic': 'tree-techniques', 'prefix': 'dsatt',
    'module': ('🌳', 'Trees and graphs'),
    'lead': 'Learn the tools that make hard tree questions quick. Turn subtrees into ranges with an Euler tour, find common ancestors with binary lifting, measure the diameter, solve problems bottom up with tree DP, get an answer for every root by rerooting, and split a tree at its centroid.',
    'desc': 'Advanced tree techniques in DSA: Euler tour with entry and exit times, subtree queries, lowest common ancestor with binary lifting, tree diameter, dynamic programming on trees, rerooting, centroid and heavy light decomposition, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 30,
    'summary': 'Euler tour times and subtree ranges, LCA with binary lifting, the diameter by two searches, take and skip tree DP, rerooting for every root, the centroid, centroid decomposition and heavy light decomposition. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['tree techniques', 'euler tour', 'tin tout', 'subtree query', 'lowest common ancestor', 'lca', 'binary lifting', 'kth ancestor', 'tree diameter', 'tree dp', 'dynamic programming on trees', 'house robber iii', 'rerooting', 'sum of distances in tree', 'centroid', 'centroid decomposition', 'heavy light decomposition', 'hld', 'minimum height trees'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('segment-trees', 'segment-trees', '🪵 Segment and Fenwick trees'),
    'next': ('graphs', 'graphs', '🕸️ Graphs'),
})
