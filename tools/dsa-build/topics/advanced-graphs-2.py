# Advanced graphs 2: bipartite graphs and two colouring, bipartite matching with augmenting paths, 0-1 BFS,
# multi-source BFS, BFS over states and 2-SAT.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('bipartite', py=r'''
from collections import deque


def two_colour(n, edges):
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    colour = [-1] * n
    for s in range(n):
        if colour[s] != -1:
            continue
        colour[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            for w in adj[v]:
                if colour[w] == -1:
                    colour[w] = 1 - colour[v]        # neighbours get the other colour
                    q.append(w)
                elif colour[w] == colour[v]:
                    return f"edge {v}-{w} joins two nodes of colour {colour[v]}, not bipartite"
    return f"two colours {colour}"


ring = [(0, 1), (1, 2), (2, 3), (3, 0), (3, 4), (4, 5)]
print("graph 1:", two_colour(6, ring))
print("graph 2:", two_colour(6, ring + [(1, 3)]))
''', js=r'''
function twoColour(n, edges) {
  const adj = Array.from({ length: n }, () => []);
  for (const [a, b] of edges) { adj[a].push(b); adj[b].push(a); }
  const colour = new Array(n).fill(-1);
  for (let s = 0; s < n; s++) {
    if (colour[s] !== -1) continue;
    colour[s] = 0;
    const q = [s];
    for (let i = 0; i < q.length; i++) {
      const v = q[i];
      for (const w of adj[v]) {
        if (colour[w] === -1) { colour[w] = 1 - colour[v]; q.push(w); }   // neighbours get the other colour
        else if (colour[w] === colour[v]) return `edge ${v}-${w} joins two nodes of colour ${colour[v]}, not bipartite`;
      }
    }
  }
  return `two colours [${colour.join(", ")}]`;
}

const ring = [[0, 1], [1, 2], [2, 3], [3, 0], [3, 4], [4, 5]];
console.log("graph 1:", twoColour(6, ring));
console.log("graph 2:", twoColour(6, ring.concat([[1, 3]])));
''', java=r'''
import java.util.*;

public class TwoColouring {
    static String twoColour(int n, int[][] edges) {
        List<List<Integer>> adj = new ArrayList<>();
        for (int i = 0; i < n; i++) adj.add(new ArrayList<>());
        for (int[] e : edges) { adj.get(e[0]).add(e[1]); adj.get(e[1]).add(e[0]); }
        int[] colour = new int[n];
        Arrays.fill(colour, -1);
        for (int s = 0; s < n; s++) {
            if (colour[s] != -1) continue;
            colour[s] = 0;
            ArrayDeque<Integer> q = new ArrayDeque<>(List.of(s));
            while (!q.isEmpty()) {
                int v = q.poll();
                for (int w : adj.get(v)) {
                    if (colour[w] == -1) { colour[w] = 1 - colour[v]; q.add(w); }   // neighbours get the other colour
                    else if (colour[w] == colour[v]) return "edge " + v + "-" + w + " joins two nodes of colour " + colour[v] + ", not bipartite";
                }
            }
        }
        return "two colours " + Arrays.toString(colour);
    }

    public static void main(String[] args) {
        int[][] ring = {{0, 1}, {1, 2}, {2, 3}, {3, 0}, {3, 4}, {4, 5}};
        System.out.println("graph 1: " + twoColour(6, ring));
        int[][] more = Arrays.copyOf(ring, ring.length + 1);
        more[ring.length] = new int[]{1, 3};
        System.out.println("graph 2: " + twoColour(6, more));
    }
}
''', ts=r'''
function twoColour(n: number, edges: number[][]): string {
  const adj: number[][] = Array.from({ length: n }, () => []);
  for (const [a, b] of edges) { adj[a].push(b); adj[b].push(a); }
  const colour: number[] = new Array(n).fill(-1);
  for (let s = 0; s < n; s++) {
    if (colour[s] !== -1) continue;
    colour[s] = 0;
    const q: number[] = [s];
    for (let i = 0; i < q.length; i++) {
      const v = q[i];
      for (const w of adj[v]) {
        if (colour[w] === -1) { colour[w] = 1 - colour[v]; q.push(w); }   // neighbours get the other colour
        else if (colour[w] === colour[v]) return `edge ${v}-${w} joins two nodes of colour ${colour[v]}, not bipartite`;
      }
    }
  }
  return `two colours [${colour.join(", ")}]`;
}

const ring: number[][] = [[0, 1], [1, 2], [2, 3], [3, 0], [3, 4], [4, 5]];
console.log("graph 1:", twoColour(6, ring));
console.log("graph 2:", twoColour(6, ring.concat([[1, 3]])));
''')

t.code('matching', py=r'''
likes = [[0, 1], [0], [1, 2], [2]]           # likes[kid] = the toys this kid is happy with
owner = [-1] * 3                             # owner[toy] = the kid holding it, or -1


def try_kid(kid, seen):
    for toy in likes[kid]:
        if toy in seen:
            continue
        seen.add(toy)
        # the toy is free, or its holder can move to another toy they like
        if owner[toy] == -1 or try_kid(owner[toy], seen):
            owner[toy] = kid
            return True
    return False


matched = 0
for kid in range(len(likes)):
    if try_kid(kid, set()):
        matched += 1
        print(f"kid {kid} gets a toy, owners now {owner}")
    else:
        print(f"kid {kid} finds no free toy and no one can move")
print("happy kids:", matched)
''', js=r'''
const likes = [[0, 1], [0], [1, 2], [2]];     // likes[kid] = the toys this kid is happy with
const owner = [-1, -1, -1];                   // owner[toy] = the kid holding it, or -1

function tryKid(kid, seen) {
  for (const toy of likes[kid]) {
    if (seen.has(toy)) continue;
    seen.add(toy);
    // the toy is free, or its holder can move to another toy they like
    if (owner[toy] === -1 || tryKid(owner[toy], seen)) { owner[toy] = kid; return true; }
  }
  return false;
}

let matched = 0;
for (let kid = 0; kid < likes.length; kid++) {
  if (tryKid(kid, new Set())) { matched++; console.log(`kid ${kid} gets a toy, owners now [${owner.join(", ")}]`); }
  else console.log(`kid ${kid} finds no free toy and no one can move`);
}
console.log("happy kids:", matched);
''', java=r'''
import java.util.*;

public class BipartiteMatching {
    static int[][] likes = {{0, 1}, {0}, {1, 2}, {2}};   // likes[kid] = the toys this kid is happy with
    static int[] owner = {-1, -1, -1};                   // owner[toy] = the kid holding it, or -1

    static boolean tryKid(int kid, boolean[] seen) {
        for (int toy : likes[kid]) {
            if (seen[toy]) continue;
            seen[toy] = true;
            // the toy is free, or its holder can move to another toy they like
            if (owner[toy] == -1 || tryKid(owner[toy], seen)) { owner[toy] = kid; return true; }
        }
        return false;
    }

    public static void main(String[] args) {
        int matched = 0;
        for (int kid = 0; kid < likes.length; kid++) {
            if (tryKid(kid, new boolean[3])) { matched++; System.out.println("kid " + kid + " gets a toy, owners now " + Arrays.toString(owner)); }
            else System.out.println("kid " + kid + " finds no free toy and no one can move");
        }
        System.out.println("happy kids: " + matched);
    }
}
''', ts=r'''
const likes: number[][] = [[0, 1], [0], [1, 2], [2]];   // likes[kid] = the toys this kid is happy with
const owner: number[] = [-1, -1, -1];                   // owner[toy] = the kid holding it, or -1

function tryKid(kid: number, seen: Set<number>): boolean {
  for (const toy of likes[kid]) {
    if (seen.has(toy)) continue;
    seen.add(toy);
    // the toy is free, or its holder can move to another toy they like
    if (owner[toy] === -1 || tryKid(owner[toy], seen)) { owner[toy] = kid; return true; }
  }
  return false;
}

let matched = 0;
for (let kid = 0; kid < likes.length; kid++) {
  if (tryKid(kid, new Set<number>())) { matched++; console.log(`kid ${kid} gets a toy, owners now [${owner.join(", ")}]`); }
  else console.log(`kid ${kid} finds no free toy and no one can move`);
}
console.log("happy kids:", matched);
''')

t.code('zeroone', py=r'''
from collections import deque

grid = ["..#..",
        "###.#",
        "...#.",
        ".##.."]
R, C = len(grid), len(grid[0])
INF = 99
cost = [[INF] * C for _ in range(R)]         # walls broken to reach each square
cost[0][0] = 0
dq = deque([(0, 0)])
while dq:
    r, c = dq.popleft()
    for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        nr, nc = r + dr, c + dc
        if 0 <= nr < R and 0 <= nc < C:
            w = 1 if grid[nr][nc] == "#" else 0   # stepping onto a wall costs one hammer hit
            if cost[r][c] + w < cost[nr][nc]:
                cost[nr][nc] = cost[r][c] + w
                if w == 0:
                    dq.appendleft((nr, nc))   # free steps go to the front
                else:
                    dq.append((nr, nc))       # paid steps go to the back
for row in cost:
    print(" ".join(str(x) for x in row))
print("walls to break to reach the corner:", cost[R - 1][C - 1])
''', js=r'''
const grid = ["..#..",
              "###.#",
              "...#.",
              ".##.."];
const R = grid.length, C = grid[0].length, INF = 99;
const cost = Array.from({ length: R }, () => new Array(C).fill(INF));   // walls broken to reach each square
cost[0][0] = 0;
const dq = [[0, 0]];                          // a plain array used as a deque
while (dq.length) {
  const [r, c] = dq.shift();
  for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const nr = r + dr, nc = c + dc;
    if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
    const w = grid[nr][nc] === "#" ? 1 : 0;   // stepping onto a wall costs one hammer hit
    if (cost[r][c] + w < cost[nr][nc]) {
      cost[nr][nc] = cost[r][c] + w;
      if (w === 0) dq.unshift([nr, nc]);      // free steps go to the front
      else dq.push([nr, nc]);                 // paid steps go to the back
    }
  }
}
for (const row of cost) console.log(row.join(" "));
console.log("walls to break to reach the corner:", cost[R - 1][C - 1]);
''', java=r'''
import java.util.*;

public class ZeroOneBfs {
    public static void main(String[] args) {
        String[] grid = {"..#..",
                         "###.#",
                         "...#.",
                         ".##.."};
        int R = grid.length, C = grid[0].length(), INF = 99;
        int[][] cost = new int[R][C];                // walls broken to reach each square
        for (int[] row : cost) Arrays.fill(row, INF);
        cost[0][0] = 0;
        ArrayDeque<int[]> dq = new ArrayDeque<>();
        dq.add(new int[]{0, 0});
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        while (!dq.isEmpty()) {
            int[] cur = dq.poll();
            int r = cur[0], c = cur[1];
            for (int[] d : dirs) {
                int nr = r + d[0], nc = c + d[1];
                if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
                int w = grid[nr].charAt(nc) == '#' ? 1 : 0;   // stepping onto a wall costs one hammer hit
                if (cost[r][c] + w < cost[nr][nc]) {
                    cost[nr][nc] = cost[r][c] + w;
                    if (w == 0) dq.addFirst(new int[]{nr, nc});   // free steps go to the front
                    else dq.addLast(new int[]{nr, nc});           // paid steps go to the back
                }
            }
        }
        for (int[] row : cost) {
            StringBuilder sb = new StringBuilder();
            for (int c = 0; c < C; c++) sb.append(c > 0 ? " " : "").append(row[c]);
            System.out.println(sb);
        }
        System.out.println("walls to break to reach the corner: " + cost[R - 1][C - 1]);
    }
}
''', ts=r'''
const grid: string[] = ["..#..",
                        "###.#",
                        "...#.",
                        ".##.."];
const R = grid.length, C = grid[0].length, INF = 99;
const cost: number[][] = Array.from({ length: R }, () => new Array(C).fill(INF));   // walls broken so far
cost[0][0] = 0;
const dq: number[][] = [[0, 0]];              // a plain array used as a deque
while (dq.length) {
  const [r, c] = dq.shift()!;
  for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const nr = r + dr, nc = c + dc;
    if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
    const w = grid[nr][nc] === "#" ? 1 : 0;   // stepping onto a wall costs one hammer hit
    if (cost[r][c] + w < cost[nr][nc]) {
      cost[nr][nc] = cost[r][c] + w;
      if (w === 0) dq.unshift([nr, nc]);      // free steps go to the front
      else dq.push([nr, nc]);                 // paid steps go to the back
    }
  }
}
for (const row of cost) console.log(row.join(" "));
console.log("walls to break to reach the corner:", cost[R - 1][C - 1]);
''')

t.code('multisource', py=r'''
from collections import deque

town = ["H....",
        ".....",
        "....H",
        "....."]
R, C = len(town), len(town[0])
dist = [[-1] * C for _ in range(R)]
q = deque()
for r in range(R):
    for c in range(C):
        if town[r][c] == "H":                # every hospital starts in the queue at distance 0
            dist[r][c] = 0
            q.append((r, c))
while q:
    r, c = q.popleft()
    for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        nr, nc = r + dr, c + dc
        if 0 <= nr < R and 0 <= nc < C and dist[nr][nc] == -1:
            dist[nr][nc] = dist[r][c] + 1    # reached first by the nearest hospital
            q.append((nr, nc))
for row in dist:
    print(" ".join(str(x) for x in row))
print("farthest home is", max(max(row) for row in dist), "steps from a hospital")
''', js=r'''
const town = ["H....",
              ".....",
              "....H",
              "....."];
const R = town.length, C = town[0].length;
const dist = Array.from({ length: R }, () => new Array(C).fill(-1));
const q = [];
for (let r = 0; r < R; r++)
  for (let c = 0; c < C; c++)
    if (town[r][c] === "H") { dist[r][c] = 0; q.push([r, c]); }   // every hospital starts at distance 0
for (let i = 0; i < q.length; i++) {
  const [r, c] = q[i];
  for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const nr = r + dr, nc = c + dc;
    if (nr >= 0 && nr < R && nc >= 0 && nc < C && dist[nr][nc] === -1) {
      dist[nr][nc] = dist[r][c] + 1;          // reached first by the nearest hospital
      q.push([nr, nc]);
    }
  }
}
for (const row of dist) console.log(row.join(" "));
console.log("farthest home is", Math.max(...dist.flat()), "steps from a hospital");
''', java=r'''
import java.util.*;

public class MultiSourceBfs {
    public static void main(String[] args) {
        String[] town = {"H....",
                         ".....",
                         "....H",
                         "....."};
        int R = town.length, C = town[0].length();
        int[][] dist = new int[R][C];
        for (int[] row : dist) Arrays.fill(row, -1);
        ArrayDeque<int[]> q = new ArrayDeque<>();
        for (int r = 0; r < R; r++)
            for (int c = 0; c < C; c++)
                if (town[r].charAt(c) == 'H') { dist[r][c] = 0; q.add(new int[]{r, c}); }   // every hospital at 0
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        int far = 0;
        while (!q.isEmpty()) {
            int[] cur = q.poll();
            for (int[] d : dirs) {
                int nr = cur[0] + d[0], nc = cur[1] + d[1];
                if (nr >= 0 && nr < R && nc >= 0 && nc < C && dist[nr][nc] == -1) {
                    dist[nr][nc] = dist[cur[0]][cur[1]] + 1;   // reached first by the nearest hospital
                    far = Math.max(far, dist[nr][nc]);
                    q.add(new int[]{nr, nc});
                }
            }
        }
        for (int[] row : dist) {
            StringBuilder sb = new StringBuilder();
            for (int c = 0; c < C; c++) sb.append(c > 0 ? " " : "").append(row[c]);
            System.out.println(sb);
        }
        System.out.println("farthest home is " + far + " steps from a hospital");
    }
}
''', ts=r'''
const town: string[] = ["H....",
                        ".....",
                        "....H",
                        "....."];
const R = town.length, C = town[0].length;
const dist: number[][] = Array.from({ length: R }, () => new Array(C).fill(-1));
const q: number[][] = [];
for (let r = 0; r < R; r++)
  for (let c = 0; c < C; c++)
    if (town[r][c] === "H") { dist[r][c] = 0; q.push([r, c]); }   // every hospital starts at distance 0
for (let i = 0; i < q.length; i++) {
  const [r, c] = q[i];
  for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const nr = r + dr, nc = c + dc;
    if (nr >= 0 && nr < R && nc >= 0 && nc < C && dist[nr][nc] === -1) {
      dist[nr][nc] = dist[r][c] + 1;          // reached first by the nearest hospital
      q.push([nr, nc]);
    }
  }
}
for (const row of dist) console.log(row.join(" "));
console.log("farthest home is", Math.max(...dist.flat()), "steps from a hospital");
''')

t.code('statebfs', py=r'''
from collections import deque

A, B, GOAL = 3, 5, 4                         # a 3 litre jug, a 5 litre jug, and we want exactly 4 litres
start = (0, 0)
came = {start: None}
q = deque([start])
while q:
    a, b = state = q.popleft()
    if b == GOAL or a == GOAL:
        break
    pour_ab = min(a, B - b)                  # how much fits when pouring a into b
    pour_ba = min(b, A - a)
    for nxt in [(A, b), (a, B), (0, b), (a, 0), (a - pour_ab, b + pour_ab), (a + pour_ba, b - pour_ba)]:
        if nxt not in came:                  # each (a, b) pair is one node of the state graph
            came[nxt] = state
            q.append(nxt)
path = []
while state is not None:
    path.append(state)
    state = came[state]
path.reverse()
print("states explored:", len(came))
print("fewest moves:", len(path) - 1)
print(" -> ".join(f"({a},{b})" for a, b in path))
''', js=r'''
const A = 3, B = 5, GOAL = 4;                 // a 3 litre jug, a 5 litre jug, and we want exactly 4 litres
const key = (a, b) => a + "," + b;
const came = new Map([[key(0, 0), null]]);
const q = [[0, 0]];
let state = null;
for (let i = 0; i < q.length; i++) {
  state = q[i];
  const [a, b] = state;
  if (a === GOAL || b === GOAL) break;
  const pourAB = Math.min(a, B - b), pourBA = Math.min(b, A - a);   // how much fits when pouring
  for (const nxt of [[A, b], [a, B], [0, b], [a, 0], [a - pourAB, b + pourAB], [a + pourBA, b - pourBA]]) {
    if (!came.has(key(...nxt))) { came.set(key(...nxt), state); q.push(nxt); }   // each pair is one node
  }
}
const path = [];
while (state !== null) { path.push(state); state = came.get(key(...state)); }
path.reverse();
console.log("states explored:", came.size);
console.log("fewest moves:", path.length - 1);
console.log(path.map(([a, b]) => `(${a},${b})`).join(" -> "));
''', java=r'''
import java.util.*;

public class JugStates {
    public static void main(String[] args) {
        int A = 3, B = 5, GOAL = 4;                  // a 3 litre jug, a 5 litre jug, and we want exactly 4 litres
        Map<List<Integer>, List<Integer>> came = new LinkedHashMap<>();
        List<Integer> start = List.of(0, 0), state = start;
        came.put(start, null);
        ArrayDeque<List<Integer>> q = new ArrayDeque<>(List.of(start));
        while (!q.isEmpty()) {
            state = q.poll();
            int a = state.get(0), b = state.get(1);
            if (a == GOAL || b == GOAL) break;
            int pourAB = Math.min(a, B - b), pourBA = Math.min(b, A - a);   // how much fits when pouring
            int[][] moves = {{A, b}, {a, B}, {0, b}, {a, 0}, {a - pourAB, b + pourAB}, {a + pourBA, b - pourBA}};
            for (int[] m : moves) {
                List<Integer> nxt = List.of(m[0], m[1]);
                if (!came.containsKey(nxt)) { came.put(nxt, state); q.add(nxt); }   // each pair is one node
            }
        }
        List<String> path = new ArrayList<>();
        for (List<Integer> s = state; s != null; s = came.get(s)) path.add("(" + s.get(0) + "," + s.get(1) + ")");
        Collections.reverse(path);
        System.out.println("states explored: " + came.size());
        System.out.println("fewest moves: " + (path.size() - 1));
        System.out.println(String.join(" -> ", path));
    }
}
''', ts=r'''
const A = 3, B = 5, GOAL = 4;                 // a 3 litre jug, a 5 litre jug, and we want exactly 4 litres
const key = (s: number[]): string => s[0] + "," + s[1];
const came = new Map<string, number[] | null>([["0,0", null]]);
const q: number[][] = [[0, 0]];
let state: number[] | null = null;
for (let i = 0; i < q.length; i++) {
  state = q[i];
  const [a, b] = state;
  if (a === GOAL || b === GOAL) break;
  const pourAB = Math.min(a, B - b), pourBA = Math.min(b, A - a);   // how much fits when pouring
  for (const nxt of [[A, b], [a, B], [0, b], [a, 0], [a - pourAB, b + pourAB], [a + pourBA, b - pourBA]]) {
    if (!came.has(key(nxt))) { came.set(key(nxt), state); q.push(nxt); }   // each pair is one node
  }
}
const path: number[][] = [];
while (state !== null) { path.push(state); state = came.get(key(state)) ?? null; }
path.reverse();
console.log("states explored:", came.size);
console.log("fewest moves:", path.length - 1);
console.log(path.map(([a, b]) => `(${a},${b})`).join(" -> "));
''')

t.code('twosat', py=r'''
# literal 2*i means "x_i is true", 2*i + 1 means "x_i is false"
def solve(n, clauses):
    N = 2 * n
    g, rg = [[] for _ in range(N)], [[] for _ in range(N)]
    for a, b in clauses:                     # (a or b) means: not a forces b, not b forces a
        g[a ^ 1].append(b); rg[b].append(a ^ 1)
        g[b ^ 1].append(a); rg[a].append(b ^ 1)
    order, seen = [], [False] * N

    def dfs1(v):
        seen[v] = True
        for w in g[v]:
            if not seen[w]:
                dfs1(w)
        order.append(v)                      # finish order

    comp = [-1] * N

    def dfs2(v, c):
        comp[v] = c
        for w in rg[v]:
            if comp[w] == -1:
                dfs2(w, c)

    for v in range(N):
        if not seen[v]:
            dfs1(v)
    c = 0
    for v in reversed(order):                # Kosaraju: components come out in topological order
        if comp[v] == -1:
            dfs2(v, c)
            c += 1
    if any(comp[2 * i] == comp[2 * i + 1] for i in range(n)):
        return None                          # x and not x force each other: impossible
    return [comp[2 * i] > comp[2 * i + 1] for i in range(n)]


T = lambda i: 2 * i
F = lambda i: 2 * i + 1
# guests 0 Ann, 1 Ben, 2 Cat: (Ann or Ben), (not Ann or Cat), (not Ben or not Cat)
print(solve(3, [(T(0), T(1)), (F(0), T(2)), (F(1), F(2))]))
print(solve(1, [(T(0), T(0)), (F(0), F(0))]))
''', js=r'''
// literal 2*i means "x_i is true", 2*i + 1 means "x_i is false"
function solve(n, clauses) {
  const N = 2 * n, g = Array.from({ length: N }, () => []), rg = Array.from({ length: N }, () => []);
  for (const [a, b] of clauses) {             // (a or b) means: not a forces b, not b forces a
    g[a ^ 1].push(b); rg[b].push(a ^ 1);
    g[b ^ 1].push(a); rg[a].push(b ^ 1);
  }
  const order = [], seen = new Array(N).fill(false), comp = new Array(N).fill(-1);
  const dfs1 = v => { seen[v] = true; for (const w of g[v]) if (!seen[w]) dfs1(w); order.push(v); };
  const dfs2 = (v, c) => { comp[v] = c; for (const w of rg[v]) if (comp[w] === -1) dfs2(w, c); };
  for (let v = 0; v < N; v++) if (!seen[v]) dfs1(v);
  let c = 0;
  for (let i = N - 1; i >= 0; i--) if (comp[order[i]] === -1) dfs2(order[i], c++);   // topological order
  for (let i = 0; i < n; i++) if (comp[2 * i] === comp[2 * i + 1]) return null;      // x and not x clash
  return Array.from({ length: n }, (_, i) => comp[2 * i] > comp[2 * i + 1]);
}

const T = i => 2 * i, F = i => 2 * i + 1;
// guests 0 Ann, 1 Ben, 2 Cat: (Ann or Ben), (not Ann or Cat), (not Ben or not Cat)
const show = r => (r === null ? "None" : `[${r.map(x => (x ? "True" : "False")).join(", ")}]`);
console.log(show(solve(3, [[T(0), T(1)], [F(0), T(2)], [F(1), F(2)]])));
console.log(show(solve(1, [[T(0), T(0)], [F(0), F(0)]])));
''', java=r'''
import java.util.*;

public class TwoSat {
    static List<List<Integer>> g, rg;
    static List<Integer> order;
    static boolean[] seen;
    static int[] comp;

    static void dfs1(int v) {
        seen[v] = true;
        for (int w : g.get(v)) if (!seen[w]) dfs1(w);
        order.add(v);                                // finish order
    }

    static void dfs2(int v, int c) {
        comp[v] = c;
        for (int w : rg.get(v)) if (comp[w] == -1) dfs2(w, c);
    }

    // literal 2*i means "x_i is true", 2*i + 1 means "x_i is false"
    static String solve(int n, int[][] clauses) {
        int N = 2 * n;
        g = new ArrayList<>(); rg = new ArrayList<>();
        for (int i = 0; i < N; i++) { g.add(new ArrayList<>()); rg.add(new ArrayList<>()); }
        for (int[] cl : clauses) {                   // (a or b) means: not a forces b, not b forces a
            int a = cl[0], b = cl[1];
            g.get(a ^ 1).add(b); rg.get(b).add(a ^ 1);
            g.get(b ^ 1).add(a); rg.get(a).add(b ^ 1);
        }
        order = new ArrayList<>(); seen = new boolean[N]; comp = new int[N];
        Arrays.fill(comp, -1);
        for (int v = 0; v < N; v++) if (!seen[v]) dfs1(v);
        int c = 0;
        for (int i = N - 1; i >= 0; i--) if (comp[order.get(i)] == -1) dfs2(order.get(i), c++);   // topological order
        List<String> res = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            if (comp[2 * i] == comp[2 * i + 1]) return "None";   // x and not x force each other
            res.add(comp[2 * i] > comp[2 * i + 1] ? "True" : "False");
        }
        return res.toString();
    }

    public static void main(String[] args) {
        // guests 0 Ann, 1 Ben, 2 Cat: (Ann or Ben), (not Ann or Cat), (not Ben or not Cat)
        System.out.println(solve(3, new int[][]{{0, 2}, {1, 4}, {3, 5}}));
        System.out.println(solve(1, new int[][]{{0, 0}, {1, 1}}));
    }
}
''', ts=r'''
// literal 2*i means "x_i is true", 2*i + 1 means "x_i is false"
function solve(n: number, clauses: number[][]): boolean[] | null {
  const N = 2 * n;
  const g: number[][] = Array.from({ length: N }, () => []), rg: number[][] = Array.from({ length: N }, () => []);
  for (const [a, b] of clauses) {             // (a or b) means: not a forces b, not b forces a
    g[a ^ 1].push(b); rg[b].push(a ^ 1);
    g[b ^ 1].push(a); rg[a].push(b ^ 1);
  }
  const order: number[] = [], seen: boolean[] = new Array(N).fill(false), comp: number[] = new Array(N).fill(-1);
  const dfs1 = (v: number): void => { seen[v] = true; for (const w of g[v]) if (!seen[w]) dfs1(w); order.push(v); };
  const dfs2 = (v: number, c: number): void => { comp[v] = c; for (const w of rg[v]) if (comp[w] === -1) dfs2(w, c); };
  for (let v = 0; v < N; v++) if (!seen[v]) dfs1(v);
  let c = 0;
  for (let i = N - 1; i >= 0; i--) if (comp[order[i]] === -1) dfs2(order[i], c++);   // topological order
  for (let i = 0; i < n; i++) if (comp[2 * i] === comp[2 * i + 1]) return null;      // x and not x clash
  return Array.from({ length: n }, (_, i) => comp[2 * i] > comp[2 * i + 1]);
}

const T = (i: number): number => 2 * i, F = (i: number): number => 2 * i + 1;
// guests 0 Ann, 1 Ben, 2 Cat: (Ann or Ben), (not Ann or Cat), (not Ben or not Cat)
const show = (r: boolean[] | null): string => (r === null ? "None" : `[${r.map(x => (x ? "True" : "False")).join(", ")}]`);
console.log(show(solve(3, [[T(0), T(1)], [F(0), T(2)], [F(1), F(2)]])));
console.log(show(solve(1, [[T(0), T(0)], [F(0), F(0)]])));
''')

# ---------------------------------------------------------------- practice programs
t.code('p_bipartite', py=r'''
from collections import deque


def is_bipartite(graph):
    colour = [-1] * len(graph)
    for s in range(len(graph)):
        if colour[s] != -1:
            continue
        colour[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            for w in graph[v]:
                if colour[w] == -1:
                    colour[w] = 1 - colour[v]
                    q.append(w)
                elif colour[w] == colour[v]:
                    return False             # an edge inside one colour: odd cycle
    return True


print(str(is_bipartite([[1, 2, 3], [0, 2], [0, 1, 3], [0, 2]])).lower())
print(str(is_bipartite([[1, 3], [0, 2], [1, 3], [0, 2]])).lower())
''', js=r'''
function isBipartite(graph) {
  const colour = new Array(graph.length).fill(-1);
  for (let s = 0; s < graph.length; s++) {
    if (colour[s] !== -1) continue;
    colour[s] = 0;
    const q = [s];
    for (let i = 0; i < q.length; i++) {
      const v = q[i];
      for (const w of graph[v]) {
        if (colour[w] === -1) { colour[w] = 1 - colour[v]; q.push(w); }
        else if (colour[w] === colour[v]) return false;   // an edge inside one colour: odd cycle
      }
    }
  }
  return true;
}

console.log(isBipartite([[1, 2, 3], [0, 2], [0, 1, 3], [0, 2]]));
console.log(isBipartite([[1, 3], [0, 2], [1, 3], [0, 2]]));
''', java=r'''
import java.util.*;

public class IsGraphBipartite {
    static boolean isBipartite(int[][] graph) {
        int[] colour = new int[graph.length];
        Arrays.fill(colour, -1);
        for (int s = 0; s < graph.length; s++) {
            if (colour[s] != -1) continue;
            colour[s] = 0;
            ArrayDeque<Integer> q = new ArrayDeque<>(List.of(s));
            while (!q.isEmpty()) {
                int v = q.poll();
                for (int w : graph[v]) {
                    if (colour[w] == -1) { colour[w] = 1 - colour[v]; q.add(w); }
                    else if (colour[w] == colour[v]) return false;   // an edge inside one colour: odd cycle
                }
            }
        }
        return true;
    }

    public static void main(String[] args) {
        System.out.println(isBipartite(new int[][]{{1, 2, 3}, {0, 2}, {0, 1, 3}, {0, 2}}));
        System.out.println(isBipartite(new int[][]{{1, 3}, {0, 2}, {1, 3}, {0, 2}}));
    }
}
''', ts=r'''
function isBipartite(graph: number[][]): boolean {
  const colour: number[] = new Array(graph.length).fill(-1);
  for (let s = 0; s < graph.length; s++) {
    if (colour[s] !== -1) continue;
    colour[s] = 0;
    const q: number[] = [s];
    for (let i = 0; i < q.length; i++) {
      const v = q[i];
      for (const w of graph[v]) {
        if (colour[w] === -1) { colour[w] = 1 - colour[v]; q.push(w); }
        else if (colour[w] === colour[v]) return false;   // an edge inside one colour: odd cycle
      }
    }
  }
  return true;
}

console.log(isBipartite([[1, 2, 3], [0, 2], [0, 1, 3], [0, 2]]));
console.log(isBipartite([[1, 3], [0, 2], [1, 3], [0, 2]]));
''')

t.code('p_oranges', py=r'''
from collections import deque


def oranges_rotting(grid):
    R, C = len(grid), len(grid[0])
    q, fresh = deque(), 0
    for r in range(R):
        for c in range(C):
            if grid[r][c] == 2:
                q.append((r, c, 0))          # every rotten orange starts the clock together
            elif grid[r][c] == 1:
                fresh += 1
    minutes = 0
    while q:
        r, c, m = q.popleft()
        minutes = max(minutes, m)
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and grid[nr][nc] == 1:
                grid[nr][nc] = 2
                fresh -= 1
                q.append((nr, nc, m + 1))
    return minutes if fresh == 0 else -1


print(oranges_rotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]))
print(oranges_rotting([[2, 1, 1], [0, 1, 1], [1, 0, 1]]))
print(oranges_rotting([[0, 2]]))
''', js=r'''
function orangesRotting(grid) {
  const R = grid.length, C = grid[0].length, q = [];
  let fresh = 0;
  for (let r = 0; r < R; r++)
    for (let c = 0; c < C; c++) {
      if (grid[r][c] === 2) q.push([r, c, 0]);   // every rotten orange starts the clock together
      else if (grid[r][c] === 1) fresh++;
    }
  let minutes = 0;
  for (let i = 0; i < q.length; i++) {
    const [r, c, m] = q[i];
    minutes = Math.max(minutes, m);
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < R && nc >= 0 && nc < C && grid[nr][nc] === 1) { grid[nr][nc] = 2; fresh--; q.push([nr, nc, m + 1]); }
    }
  }
  return fresh === 0 ? minutes : -1;
}

console.log(orangesRotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]));
console.log(orangesRotting([[2, 1, 1], [0, 1, 1], [1, 0, 1]]));
console.log(orangesRotting([[0, 2]]));
''', java=r'''
import java.util.*;

public class RottingOranges {
    static int orangesRotting(int[][] grid) {
        int R = grid.length, C = grid[0].length, fresh = 0;
        ArrayDeque<int[]> q = new ArrayDeque<>();
        for (int r = 0; r < R; r++)
            for (int c = 0; c < C; c++) {
                if (grid[r][c] == 2) q.add(new int[]{r, c, 0});   // every rotten orange starts together
                else if (grid[r][c] == 1) fresh++;
            }
        int minutes = 0;
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        while (!q.isEmpty()) {
            int[] cur = q.poll();
            minutes = Math.max(minutes, cur[2]);
            for (int[] d : dirs) {
                int nr = cur[0] + d[0], nc = cur[1] + d[1];
                if (nr >= 0 && nr < R && nc >= 0 && nc < C && grid[nr][nc] == 1) { grid[nr][nc] = 2; fresh--; q.add(new int[]{nr, nc, cur[2] + 1}); }
            }
        }
        return fresh == 0 ? minutes : -1;
    }

    public static void main(String[] args) {
        System.out.println(orangesRotting(new int[][]{{2, 1, 1}, {1, 1, 0}, {0, 1, 1}}));
        System.out.println(orangesRotting(new int[][]{{2, 1, 1}, {0, 1, 1}, {1, 0, 1}}));
        System.out.println(orangesRotting(new int[][]{{0, 2}}));
    }
}
''', ts=r'''
function orangesRotting(grid: number[][]): number {
  const R = grid.length, C = grid[0].length, q: number[][] = [];
  let fresh = 0;
  for (let r = 0; r < R; r++)
    for (let c = 0; c < C; c++) {
      if (grid[r][c] === 2) q.push([r, c, 0]);   // every rotten orange starts the clock together
      else if (grid[r][c] === 1) fresh++;
    }
  let minutes = 0;
  for (let i = 0; i < q.length; i++) {
    const [r, c, m] = q[i];
    minutes = Math.max(minutes, m);
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < R && nc >= 0 && nc < C && grid[nr][nc] === 1) { grid[nr][nc] = 2; fresh--; q.push([nr, nc, m + 1]); }
    }
  }
  return fresh === 0 ? minutes : -1;
}

console.log(orangesRotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]));
console.log(orangesRotting([[2, 1, 1], [0, 1, 1], [1, 0, 1]]));
console.log(orangesRotting([[0, 2]]));
''')

t.code('p_bipartition', py=r'''
def possible_bipartition(n, dislikes):
    adj = [[] for _ in range(n + 1)]
    for a, b in dislikes:
        adj[a].append(b)
        adj[b].append(a)
    group = [0] * (n + 1)                    # 0 = not placed, 1 or -1 = the two groups

    def place(v, g):
        group[v] = g
        for w in adj[v]:
            if group[w] == g:
                return False                 # two people who dislike each other in one group
            if group[w] == 0 and not place(w, -g):
                return False
        return True

    return all(group[v] != 0 or place(v, 1) for v in range(1, n + 1))


print(str(possible_bipartition(4, [[1, 2], [1, 3], [2, 4]])).lower())
print(str(possible_bipartition(3, [[1, 2], [1, 3], [2, 3]])).lower())
''', js=r'''
function possibleBipartition(n, dislikes) {
  const adj = Array.from({ length: n + 1 }, () => []);
  for (const [a, b] of dislikes) { adj[a].push(b); adj[b].push(a); }
  const group = new Array(n + 1).fill(0);     // 0 = not placed, 1 or -1 = the two groups
  const place = (v, g) => {
    group[v] = g;
    for (const w of adj[v]) {
      if (group[w] === g) return false;       // two people who dislike each other in one group
      if (group[w] === 0 && !place(w, -g)) return false;
    }
    return true;
  };
  for (let v = 1; v <= n; v++) if (group[v] === 0 && !place(v, 1)) return false;
  return true;
}

console.log(possibleBipartition(4, [[1, 2], [1, 3], [2, 4]]));
console.log(possibleBipartition(3, [[1, 2], [1, 3], [2, 3]]));
''', java=r'''
import java.util.*;

public class PossibleBipartition {
    static List<List<Integer>> adj;
    static int[] group;                              // 0 = not placed, 1 or -1 = the two groups

    static boolean place(int v, int g) {
        group[v] = g;
        for (int w : adj.get(v)) {
            if (group[w] == g) return false;         // two people who dislike each other in one group
            if (group[w] == 0 && !place(w, -g)) return false;
        }
        return true;
    }

    static boolean possibleBipartition(int n, int[][] dislikes) {
        adj = new ArrayList<>();
        for (int i = 0; i <= n; i++) adj.add(new ArrayList<>());
        for (int[] d : dislikes) { adj.get(d[0]).add(d[1]); adj.get(d[1]).add(d[0]); }
        group = new int[n + 1];
        for (int v = 1; v <= n; v++) if (group[v] == 0 && !place(v, 1)) return false;
        return true;
    }

    public static void main(String[] args) {
        System.out.println(possibleBipartition(4, new int[][]{{1, 2}, {1, 3}, {2, 4}}));
        System.out.println(possibleBipartition(3, new int[][]{{1, 2}, {1, 3}, {2, 3}}));
    }
}
''', ts=r'''
function possibleBipartition(n: number, dislikes: number[][]): boolean {
  const adj: number[][] = Array.from({ length: n + 1 }, () => []);
  for (const [a, b] of dislikes) { adj[a].push(b); adj[b].push(a); }
  const group: number[] = new Array(n + 1).fill(0);   // 0 = not placed, 1 or -1 = the two groups
  const place = (v: number, g: number): boolean => {
    group[v] = g;
    for (const w of adj[v]) {
      if (group[w] === g) return false;       // two people who dislike each other in one group
      if (group[w] === 0 && !place(w, -g)) return false;
    }
    return true;
  };
  for (let v = 1; v <= n; v++) if (group[v] === 0 && !place(v, 1)) return false;
  return true;
}

console.log(possibleBipartition(4, [[1, 2], [1, 3], [2, 4]]));
console.log(possibleBipartition(3, [[1, 2], [1, 3], [2, 3]]));
''')

t.code('p_peak', py=r'''
from collections import deque


def highest_peak(is_water):
    R, C = len(is_water), len(is_water[0])
    h = [[-1] * C for _ in range(R)]
    q = deque()
    for r in range(R):
        for c in range(C):
            if is_water[r][c]:
                h[r][c] = 0                  # all water cells are sources at height 0
                q.append((r, c))
    while q:
        r, c = q.popleft()
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and h[nr][nc] == -1:
                h[nr][nc] = h[r][c] + 1      # one more than the nearest water
                q.append((nr, nc))
    return h


print(highest_peak([[0, 1], [0, 0]]))
print(highest_peak([[0, 0, 1], [1, 0, 0], [0, 0, 0]]))
''', js=r'''
function highestPeak(isWater) {
  const R = isWater.length, C = isWater[0].length;
  const h = Array.from({ length: R }, () => new Array(C).fill(-1)), q = [];
  for (let r = 0; r < R; r++)
    for (let c = 0; c < C; c++) if (isWater[r][c]) { h[r][c] = 0; q.push([r, c]); }   // water starts at 0
  for (let i = 0; i < q.length; i++) {
    const [r, c] = q[i];
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < R && nc >= 0 && nc < C && h[nr][nc] === -1) { h[nr][nc] = h[r][c] + 1; q.push([nr, nc]); }
    }
  }
  return h;
}

const show = g => `[${g.map(r => `[${r.join(", ")}]`).join(", ")}]`;
console.log(show(highestPeak([[0, 1], [0, 0]])));
console.log(show(highestPeak([[0, 0, 1], [1, 0, 0], [0, 0, 0]])));
''', java=r'''
import java.util.*;

public class MapOfHighestPeak {
    static int[][] highestPeak(int[][] isWater) {
        int R = isWater.length, C = isWater[0].length;
        int[][] h = new int[R][C];
        ArrayDeque<int[]> q = new ArrayDeque<>();
        for (int r = 0; r < R; r++)
            for (int c = 0; c < C; c++) {
                h[r][c] = -1;
                if (isWater[r][c] == 1) { h[r][c] = 0; q.add(new int[]{r, c}); }   // water starts at 0
            }
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        while (!q.isEmpty()) {
            int[] cur = q.poll();
            for (int[] d : dirs) {
                int nr = cur[0] + d[0], nc = cur[1] + d[1];
                if (nr >= 0 && nr < R && nc >= 0 && nc < C && h[nr][nc] == -1) { h[nr][nc] = h[cur[0]][cur[1]] + 1; q.add(new int[]{nr, nc}); }
            }
        }
        return h;
    }

    public static void main(String[] args) {
        System.out.println(Arrays.deepToString(highestPeak(new int[][]{{0, 1}, {0, 0}})));
        System.out.println(Arrays.deepToString(highestPeak(new int[][]{{0, 0, 1}, {1, 0, 0}, {0, 0, 0}})));
    }
}
''', ts=r'''
function highestPeak(isWater: number[][]): number[][] {
  const R = isWater.length, C = isWater[0].length;
  const h: number[][] = Array.from({ length: R }, () => new Array(C).fill(-1)), q: number[][] = [];
  for (let r = 0; r < R; r++)
    for (let c = 0; c < C; c++) if (isWater[r][c]) { h[r][c] = 0; q.push([r, c]); }   // water starts at 0
  for (let i = 0; i < q.length; i++) {
    const [r, c] = q[i];
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < R && nc >= 0 && nc < C && h[nr][nc] === -1) { h[nr][nc] = h[r][c] + 1; q.push([nr, nc]); }
    }
  }
  return h;
}

const show = (g: number[][]): string => `[${g.map(r => `[${r.join(", ")}]`).join(", ")}]`;
console.log(show(highestPeak([[0, 1], [0, 0]])));
console.log(show(highestPeak([[0, 0, 1], [1, 0, 0], [0, 0, 0]])));
''')

t.code('p_obstacles', py=r'''
from collections import deque


def minimum_obstacles(grid):
    R, C = len(grid), len(grid[0])
    cost = [[float('inf')] * C for _ in range(R)]
    cost[0][0] = 0
    dq = deque([(0, 0)])
    while dq:
        r, c = dq.popleft()
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and cost[r][c] + grid[nr][nc] < cost[nr][nc]:
                cost[nr][nc] = cost[r][c] + grid[nr][nc]
                if grid[nr][nc] == 0:
                    dq.appendleft((nr, nc))   # weight 0: front of the deque
                else:
                    dq.append((nr, nc))       # weight 1: back of the deque
    return cost[R - 1][C - 1]


print(minimum_obstacles([[0, 1, 1], [1, 1, 0], [1, 1, 0]]))
print(minimum_obstacles([[0, 1, 0, 0, 0], [0, 1, 0, 1, 0], [0, 0, 0, 1, 0]]))
''', js=r'''
function minimumObstacles(grid) {
  const R = grid.length, C = grid[0].length;
  const cost = Array.from({ length: R }, () => new Array(C).fill(Infinity));
  cost[0][0] = 0;
  const dq = [[0, 0]];
  while (dq.length) {
    const [r, c] = dq.shift();
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr < 0 || nr >= R || nc < 0 || nc >= C || cost[r][c] + grid[nr][nc] >= cost[nr][nc]) continue;
      cost[nr][nc] = cost[r][c] + grid[nr][nc];
      if (grid[nr][nc] === 0) dq.unshift([nr, nc]);   // weight 0: front of the deque
      else dq.push([nr, nc]);                         // weight 1: back of the deque
    }
  }
  return cost[R - 1][C - 1];
}

console.log(minimumObstacles([[0, 1, 1], [1, 1, 0], [1, 1, 0]]));
console.log(minimumObstacles([[0, 1, 0, 0, 0], [0, 1, 0, 1, 0], [0, 0, 0, 1, 0]]));
''', java=r'''
import java.util.*;

public class MinimumObstacleRemoval {
    static int minimumObstacles(int[][] grid) {
        int R = grid.length, C = grid[0].length;
        int[][] cost = new int[R][C];
        for (int[] row : cost) Arrays.fill(row, Integer.MAX_VALUE);
        cost[0][0] = 0;
        ArrayDeque<int[]> dq = new ArrayDeque<>();
        dq.add(new int[]{0, 0});
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        while (!dq.isEmpty()) {
            int[] cur = dq.poll();
            for (int[] d : dirs) {
                int nr = cur[0] + d[0], nc = cur[1] + d[1];
                if (nr < 0 || nr >= R || nc < 0 || nc >= C || cost[cur[0]][cur[1]] + grid[nr][nc] >= cost[nr][nc]) continue;
                cost[nr][nc] = cost[cur[0]][cur[1]] + grid[nr][nc];
                if (grid[nr][nc] == 0) dq.addFirst(new int[]{nr, nc});   // weight 0: front of the deque
                else dq.addLast(new int[]{nr, nc});                      // weight 1: back of the deque
            }
        }
        return cost[R - 1][C - 1];
    }

    public static void main(String[] args) {
        System.out.println(minimumObstacles(new int[][]{{0, 1, 1}, {1, 1, 0}, {1, 1, 0}}));
        System.out.println(minimumObstacles(new int[][]{{0, 1, 0, 0, 0}, {0, 1, 0, 1, 0}, {0, 0, 0, 1, 0}}));
    }
}
''', ts=r'''
function minimumObstacles(grid: number[][]): number {
  const R = grid.length, C = grid[0].length;
  const cost: number[][] = Array.from({ length: R }, () => new Array(C).fill(Infinity));
  cost[0][0] = 0;
  const dq: number[][] = [[0, 0]];
  while (dq.length) {
    const [r, c] = dq.shift()!;
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr < 0 || nr >= R || nc < 0 || nc >= C || cost[r][c] + grid[nr][nc] >= cost[nr][nc]) continue;
      cost[nr][nc] = cost[r][c] + grid[nr][nc];
      if (grid[nr][nc] === 0) dq.unshift([nr, nc]);   // weight 0: front of the deque
      else dq.push([nr, nc]);                         // weight 1: back of the deque
    }
  }
  return cost[R - 1][C - 1];
}

console.log(minimumObstacles([[0, 1, 1], [1, 1, 0], [1, 1, 0]]));
console.log(minimumObstacles([[0, 1, 0, 0, 0], [0, 1, 0, 1, 0], [0, 0, 0, 1, 0]]));
''')

t.code('p_alternating', py=r'''
from collections import deque


def shortest_alternating_paths(n, red_edges, blue_edges):
    adj = [[] for _ in range(n)]
    for a, b in red_edges:
        adj[a].append((b, 0))                # colour 0 = red
    for a, b in blue_edges:
        adj[a].append((b, 1))                # colour 1 = blue
    ans = [-1] * n
    seen = {(0, 0), (0, 1)}                  # a state is (node, colour of the last edge used)
    q = deque([(0, 0, -1)])                  # node, steps, last colour (-1 = none yet)
    while q:
        v, d, last = q.popleft()
        if ans[v] == -1:
            ans[v] = d
        for w, col in adj[v]:
            if col != last and (w, col) not in seen:
                seen.add((w, col))
                q.append((w, d + 1, col))
    return ans


print(shortest_alternating_paths(3, [[0, 1], [1, 2]], []))
print(shortest_alternating_paths(3, [[0, 1]], [[1, 2]]))
print(shortest_alternating_paths(4, [[0, 1], [1, 2], [0, 3]], [[1, 3], [3, 2]]))
''', js=r'''
function shortestAlternatingPaths(n, redEdges, blueEdges) {
  const adj = Array.from({ length: n }, () => []);
  for (const [a, b] of redEdges) adj[a].push([b, 0]);    // colour 0 = red
  for (const [a, b] of blueEdges) adj[a].push([b, 1]);   // colour 1 = blue
  const ans = new Array(n).fill(-1);
  const seen = new Set(["0,0", "0,1"]);       // a state is (node, colour of the last edge used)
  const q = [[0, 0, -1]];                     // node, steps, last colour (-1 = none yet)
  for (let i = 0; i < q.length; i++) {
    const [v, d, last] = q[i];
    if (ans[v] === -1) ans[v] = d;
    for (const [w, col] of adj[v])
      if (col !== last && !seen.has(w + "," + col)) { seen.add(w + "," + col); q.push([w, d + 1, col]); }
  }
  return ans;
}

const show = a => `[${a.join(", ")}]`;
console.log(show(shortestAlternatingPaths(3, [[0, 1], [1, 2]], [])));
console.log(show(shortestAlternatingPaths(3, [[0, 1]], [[1, 2]])));
console.log(show(shortestAlternatingPaths(4, [[0, 1], [1, 2], [0, 3]], [[1, 3], [3, 2]])));
''', java=r'''
import java.util.*;

public class AlternatingColours {
    static int[] shortestAlternatingPaths(int n, int[][] redEdges, int[][] blueEdges) {
        List<List<int[]>> adj = new ArrayList<>();
        for (int i = 0; i < n; i++) adj.add(new ArrayList<>());
        for (int[] e : redEdges) adj.get(e[0]).add(new int[]{e[1], 0});    // colour 0 = red
        for (int[] e : blueEdges) adj.get(e[0]).add(new int[]{e[1], 1});   // colour 1 = blue
        int[] ans = new int[n];
        Arrays.fill(ans, -1);
        boolean[][] seen = new boolean[n][2];        // a state is (node, colour of the last edge used)
        seen[0][0] = seen[0][1] = true;
        ArrayDeque<int[]> q = new ArrayDeque<>();
        q.add(new int[]{0, 0, -1});                  // node, steps, last colour (-1 = none yet)
        while (!q.isEmpty()) {
            int[] cur = q.poll();
            if (ans[cur[0]] == -1) ans[cur[0]] = cur[1];
            for (int[] wc : adj.get(cur[0]))
                if (wc[1] != cur[2] && !seen[wc[0]][wc[1]]) { seen[wc[0]][wc[1]] = true; q.add(new int[]{wc[0], cur[1] + 1, wc[1]}); }
        }
        return ans;
    }

    public static void main(String[] args) {
        System.out.println(Arrays.toString(shortestAlternatingPaths(3, new int[][]{{0, 1}, {1, 2}}, new int[][]{})));
        System.out.println(Arrays.toString(shortestAlternatingPaths(3, new int[][]{{0, 1}}, new int[][]{{1, 2}})));
        System.out.println(Arrays.toString(shortestAlternatingPaths(4, new int[][]{{0, 1}, {1, 2}, {0, 3}}, new int[][]{{1, 3}, {3, 2}})));
    }
}
''', ts=r'''
function shortestAlternatingPaths(n: number, redEdges: number[][], blueEdges: number[][]): number[] {
  const adj: [number, number][][] = Array.from({ length: n }, () => []);
  for (const [a, b] of redEdges) adj[a].push([b, 0]);    // colour 0 = red
  for (const [a, b] of blueEdges) adj[a].push([b, 1]);   // colour 1 = blue
  const ans: number[] = new Array(n).fill(-1);
  const seen = new Set<string>(["0,0", "0,1"]);   // a state is (node, colour of the last edge used)
  const q: number[][] = [[0, 0, -1]];         // node, steps, last colour (-1 = none yet)
  for (let i = 0; i < q.length; i++) {
    const [v, d, last] = q[i];
    if (ans[v] === -1) ans[v] = d;
    for (const [w, col] of adj[v])
      if (col !== last && !seen.has(w + "," + col)) { seen.add(w + "," + col); q.push([w, d + 1, col]); }
  }
  return ans;
}

const show = (a: number[]): string => `[${a.join(", ")}]`;
console.log(show(shortestAlternatingPaths(3, [[0, 1], [1, 2]], [])));
console.log(show(shortestAlternatingPaths(3, [[0, 1]], [[1, 2]])));
console.log(show(shortestAlternatingPaths(4, [[0, 1], [1, 2], [0, 3]], [[1, 3], [3, 2]])));
''')

t.code('p_keys', py=r'''
from collections import deque


def shortest_path_all_keys(grid):
    R, C = len(grid), len(grid[0])
    keys = 0
    for r in range(R):
        for c in range(C):
            if grid[r][c] == "@":
                sr, sc = r, c
            elif grid[r][c].islower():
                keys += 1
    full = (1 << keys) - 1
    seen = {(sr, sc, 0)}                     # a state is (row, col, keys held as bits)
    q = deque([(sr, sc, 0, 0)])
    while q:
        r, c, mask, d = q.popleft()
        if mask == full:
            return d
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < R and 0 <= nc < C) or grid[nr][nc] == "#":
                continue
            ch, m = grid[nr][nc], mask
            if ch.isupper() and not mask >> (ord(ch) - 65) & 1:
                continue                     # a locked door and no key for it yet
            if ch.islower():
                m |= 1 << (ord(ch) - 97)     # pick up the key
            if (nr, nc, m) not in seen:
                seen.add((nr, nc, m))
                q.append((nr, nc, m, d + 1))
    return -1


print(shortest_path_all_keys(["@.a..", "###.#", "b.A.B"]))
print(shortest_path_all_keys(["@..aA", "..B#.", "....b"]))
print(shortest_path_all_keys(["@Aa"]))
''', js=r'''
function shortestPathAllKeys(grid) {
  const R = grid.length, C = grid[0].length;
  let sr = 0, sc = 0, keys = 0;
  for (let r = 0; r < R; r++)
    for (let c = 0; c < C; c++) {
      if (grid[r][c] === "@") { sr = r; sc = c; }
      else if (/[a-f]/.test(grid[r][c])) keys++;
    }
  const full = (1 << keys) - 1;
  const seen = new Set([`${sr},${sc},0`]);    // a state is (row, col, keys held as bits)
  const q = [[sr, sc, 0, 0]];
  for (let i = 0; i < q.length; i++) {
    const [r, c, mask, d] = q[i];
    if (mask === full) return d;
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr < 0 || nr >= R || nc < 0 || nc >= C || grid[nr][nc] === "#") continue;
      const ch = grid[nr][nc];
      let m = mask;
      if (/[A-F]/.test(ch) && !((mask >> (ch.charCodeAt(0) - 65)) & 1)) continue;   // locked, no key yet
      if (/[a-f]/.test(ch)) m |= 1 << (ch.charCodeAt(0) - 97);                       // pick up the key
      if (!seen.has(`${nr},${nc},${m}`)) { seen.add(`${nr},${nc},${m}`); q.push([nr, nc, m, d + 1]); }
    }
  }
  return -1;
}

console.log(shortestPathAllKeys(["@.a..", "###.#", "b.A.B"]));
console.log(shortestPathAllKeys(["@..aA", "..B#.", "....b"]));
console.log(shortestPathAllKeys(["@Aa"]));
''', java=r'''
import java.util.*;

public class AllKeys {
    static int shortestPathAllKeys(String[] grid) {
        int R = grid.length, C = grid[0].length(), sr = 0, sc = 0, keys = 0;
        for (int r = 0; r < R; r++)
            for (int c = 0; c < C; c++) {
                char ch = grid[r].charAt(c);
                if (ch == '@') { sr = r; sc = c; }
                else if (ch >= 'a' && ch <= 'f') keys++;
            }
        int full = (1 << keys) - 1;
        boolean[][][] seen = new boolean[R][C][1 << keys];   // a state is (row, col, keys held as bits)
        seen[sr][sc][0] = true;
        ArrayDeque<int[]> q = new ArrayDeque<>();
        q.add(new int[]{sr, sc, 0, 0});
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        while (!q.isEmpty()) {
            int[] cur = q.poll();
            if (cur[2] == full) return cur[3];
            for (int[] d : dirs) {
                int nr = cur[0] + d[0], nc = cur[1] + d[1];
                if (nr < 0 || nr >= R || nc < 0 || nc >= C || grid[nr].charAt(nc) == '#') continue;
                char ch = grid[nr].charAt(nc);
                int m = cur[2];
                if (ch >= 'A' && ch <= 'F' && ((m >> (ch - 'A')) & 1) == 0) continue;   // locked, no key yet
                if (ch >= 'a' && ch <= 'f') m |= 1 << (ch - 'a');                       // pick up the key
                if (!seen[nr][nc][m]) { seen[nr][nc][m] = true; q.add(new int[]{nr, nc, m, cur[3] + 1}); }
            }
        }
        return -1;
    }

    public static void main(String[] args) {
        System.out.println(shortestPathAllKeys(new String[]{"@.a..", "###.#", "b.A.B"}));
        System.out.println(shortestPathAllKeys(new String[]{"@..aA", "..B#.", "....b"}));
        System.out.println(shortestPathAllKeys(new String[]{"@Aa"}));
    }
}
''', ts=r'''
function shortestPathAllKeys(grid: string[]): number {
  const R = grid.length, C = grid[0].length;
  let sr = 0, sc = 0, keys = 0;
  for (let r = 0; r < R; r++)
    for (let c = 0; c < C; c++) {
      if (grid[r][c] === "@") { sr = r; sc = c; }
      else if (/[a-f]/.test(grid[r][c])) keys++;
    }
  const full = (1 << keys) - 1;
  const seen = new Set<string>([`${sr},${sc},0`]);   // a state is (row, col, keys held as bits)
  const q: number[][] = [[sr, sc, 0, 0]];
  for (let i = 0; i < q.length; i++) {
    const [r, c, mask, d] = q[i];
    if (mask === full) return d;
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr < 0 || nr >= R || nc < 0 || nc >= C || grid[nr][nc] === "#") continue;
      const ch = grid[nr][nc];
      let m = mask;
      if (/[A-F]/.test(ch) && !((mask >> (ch.charCodeAt(0) - 65)) & 1)) continue;   // locked, no key yet
      if (/[a-f]/.test(ch)) m |= 1 << (ch.charCodeAt(0) - 97);                       // pick up the key
      if (!seen.has(`${nr},${nc},${m}`)) { seen.add(`${nr},${nc},${m}`); q.push([nr, nc, m, d + 1]); }
    }
  }
  return -1;
}

console.log(shortestPathAllKeys(["@.a..", "###.#", "b.A.B"]));
console.log(shortestPathAllKeys(["@..aA", "..B#.", "....b"]));
console.log(shortestPathAllKeys(["@Aa"]));
''')

t.code('p_eliminate', py=r'''
from collections import deque


def shortest_path(grid, k):
    R, C = len(grid), len(grid[0])
    seen = {(0, 0, k)}                       # a state is (row, col, walls we may still break)
    q = deque([(0, 0, k, 0)])
    while q:
        r, c, left, d = q.popleft()
        if (r, c) == (R - 1, C - 1):
            return d
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C:
                nl = left - grid[nr][nc]     # walking into a wall uses one break
                if nl >= 0 and (nr, nc, nl) not in seen:
                    seen.add((nr, nc, nl))
                    q.append((nr, nc, nl, d + 1))
    return -1


print(shortest_path([[0, 0, 0], [1, 1, 0], [0, 0, 0], [0, 1, 1], [0, 0, 0]], 1))
print(shortest_path([[0, 1, 1], [1, 1, 1], [1, 0, 0]], 1))
''', js=r'''
function shortestPath(grid, k) {
  const R = grid.length, C = grid[0].length;
  const seen = new Set([`0,0,${k}`]);         // a state is (row, col, walls we may still break)
  const q = [[0, 0, k, 0]];
  for (let i = 0; i < q.length; i++) {
    const [r, c, left, d] = q[i];
    if (r === R - 1 && c === C - 1) return d;
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
      const nl = left - grid[nr][nc];         // walking into a wall uses one break
      if (nl >= 0 && !seen.has(`${nr},${nc},${nl}`)) { seen.add(`${nr},${nc},${nl}`); q.push([nr, nc, nl, d + 1]); }
    }
  }
  return -1;
}

console.log(shortestPath([[0, 0, 0], [1, 1, 0], [0, 0, 0], [0, 1, 1], [0, 0, 0]], 1));
console.log(shortestPath([[0, 1, 1], [1, 1, 1], [1, 0, 0]], 1));
''', java=r'''
import java.util.*;

public class ObstaclesElimination {
    static int shortestPath(int[][] grid, int k) {
        int R = grid.length, C = grid[0].length;
        boolean[][][] seen = new boolean[R][C][k + 1];   // a state is (row, col, walls we may still break)
        seen[0][0][k] = true;
        ArrayDeque<int[]> q = new ArrayDeque<>();
        q.add(new int[]{0, 0, k, 0});
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        while (!q.isEmpty()) {
            int[] cur = q.poll();
            if (cur[0] == R - 1 && cur[1] == C - 1) return cur[3];
            for (int[] d : dirs) {
                int nr = cur[0] + d[0], nc = cur[1] + d[1];
                if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
                int nl = cur[2] - grid[nr][nc];          // walking into a wall uses one break
                if (nl >= 0 && !seen[nr][nc][nl]) { seen[nr][nc][nl] = true; q.add(new int[]{nr, nc, nl, cur[3] + 1}); }
            }
        }
        return -1;
    }

    public static void main(String[] args) {
        System.out.println(shortestPath(new int[][]{{0, 0, 0}, {1, 1, 0}, {0, 0, 0}, {0, 1, 1}, {0, 0, 0}}, 1));
        System.out.println(shortestPath(new int[][]{{0, 1, 1}, {1, 1, 1}, {1, 0, 0}}, 1));
    }
}
''', ts=r'''
function shortestPath(grid: number[][], k: number): number {
  const R = grid.length, C = grid[0].length;
  const seen = new Set<string>([`0,0,${k}`]); // a state is (row, col, walls we may still break)
  const q: number[][] = [[0, 0, k, 0]];
  for (let i = 0; i < q.length; i++) {
    const [r, c, left, d] = q[i];
    if (r === R - 1 && c === C - 1) return d;
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
      const nl = left - grid[nr][nc];         // walking into a wall uses one break
      if (nl >= 0 && !seen.has(`${nr},${nc},${nl}`)) { seen.add(`${nr},${nc},${nl}`); q.push([nr, nc, nl, d + 1]); }
    }
  }
  return -1;
}

console.log(shortestPath([[0, 0, 0], [1, 1, 0], [0, 0, 0], [0, 1, 1], [0, 0, 0]], 1));
console.log(shortestPath([[0, 1, 1], [1, 1, 1], [1, 0, 0]], 1));
''')

# ---------------------------------------------------------------- practice
t.leet(785, 'e', 'p_bipartite', title='Is Graph Bipartite?', url='https://leetcode.com/problems/is-graph-bipartite/', diff='Medium',
       statement='<p>graph[i] lists the neighbours of node i in an undirected graph, which may have several separate parts. Return true if the nodes can be split into two groups so that every edge goes between the groups.</p>',
       example='[[1,2,3],[0,2],[0,1,3],[0,2]]  →  false\n[[1,3],[0,2],[1,3],[0,2]]  →  true',
       hint='Paint a start node one colour, its neighbours the other colour, and so on. Look for an edge whose two ends got the same colour.',
       approach='<p>Two colouring with breadth first search from every uncoloured node, because the graph may be in pieces. A neighbour gets the opposite colour. Meeting a neighbour that already has the same colour proves an odd cycle, so the answer is false.</p>',
       time='O(n + e)', space='O(n)')
t.leet(994, 'e', 'p_oranges', title='Rotting Oranges', url='https://leetcode.com/problems/rotting-oranges/', diff='Medium',
       statement='<p>In a grid, 0 is empty, 1 is a fresh orange and 2 is a rotten one. Every minute, fresh oranges next to a rotten one turn rotten. Return the minutes until no fresh orange is left, or −1 if that never happens.</p>',
       example='[[2,1,1],[1,1,0],[0,1,1]]  →  4\n[[2,1,1],[0,1,1],[1,0,1]]  →  -1\n[[0,2]]  →  0',
       hint='All rotten oranges spread at the same time. Put all of them in the queue before you start.',
       approach='<p>Multi-source breadth first search. Every rotten orange enters the queue at minute 0. Each fresh neighbour becomes rotten at the current minute plus 1. Count the fresh oranges, and if any remain at the end, return −1.</p>',
       time='O(R × C)', space='O(R × C)')
t.leet(886, 'm', 'p_bipartition', title='Possible Bipartition', url='https://leetcode.com/problems/possible-bipartition/', diff='Medium',
       statement='<p>Split n people into two groups. dislikes[i] = [a, b] means a and b must be in different groups. Return true if this is possible.</p>',
       example='n = 4, dislikes = [[1,2],[1,3],[2,4]]  →  true\nn = 3, dislikes = [[1,2],[1,3],[2,3]]  →  false',
       hint='"Must be in different groups" is an edge. The question is whether the graph is bipartite.',
       approach='<p>Build the dislike graph and two colour it with a depth first search, starting from every person not yet placed. A dislike edge inside one group means three or more people dislike each other in an odd ring, which no split can fix.</p>',
       time='O(n + e)', space='O(n + e)')
t.leet(1765, 'm', 'p_peak', title='Map of Highest Peak', url='https://leetcode.com/problems/map-of-highest-peak/', diff='Medium',
       statement='<p>Water cells must have height 0, and neighbouring cells may differ by at most 1. Return heights that make the tallest cell as tall as possible.</p>',
       example='[[0,1],[0,0]]  →  [[1,0],[2,1]]\n[[0,0,1],[1,0,0],[0,0,0]]  →  [[1,1,0],[0,1,1],[1,2,2]]',
       hint='The best height of a cell is its distance to the nearest water.',
       approach='<p>Start a breadth first search from every water cell at once. Each land cell gets 1 more than the cell that reached it first. That is its distance to the nearest water, which is the highest the rule allows.</p>',
       time='O(R × C)', space='O(R × C)')
t.leet(2290, 'h', 'p_obstacles', title='Minimum Obstacle Removal to Reach Corner', url='https://leetcode.com/problems/minimum-obstacle-removal-to-reach-corner/', diff='Hard',
       statement='<p>In a grid, 0 is empty and 1 is an obstacle you may remove. Moving from the top left to the bottom right, return the fewest obstacles you must remove.</p>',
       example='[[0,1,1],[1,1,0],[1,1,0]]  →  2\n[[0,1,0,0,0],[0,1,0,1,0],[0,0,0,1,0]]  →  0',
       hint='Stepping onto an empty cell costs 0, onto an obstacle costs 1. Only two weights.',
       approach='<p>0-1 BFS. Use a deque: a step with weight 0 goes to the front, a step with weight 1 goes to the back. The deque then always pops the cheapest cell, like Dijkstra, but with no heap, so it runs in linear time.</p>',
       time='O(R × C)', space='O(R × C)')
t.leet(1129, 'h', 'p_alternating', title='Shortest Path with Alternating Colors', url='https://leetcode.com/problems/shortest-path-with-alternating-colors/', diff='Medium',
       statement='<p>A directed graph has red edges and blue edges. For each node, return the length of the shortest path from node 0 whose edge colours alternate, or −1.</p>',
       example='n = 3, red = [[0,1],[1,2]], blue = []  →  [0, 1, -1]\nn = 3, red = [[0,1]], blue = [[1,2]]  →  [0, 1, 2]',
       hint='Reaching a node by a red edge is a different situation from reaching it by a blue one.',
       approach='<p>Breadth first search over states (node, colour of the last edge). From a state, only edges of the other colour may be used. The first time any state of a node is reached gives that node\'s answer.</p>',
       time='O(n + e)', space='O(n + e)')
t.leet(864, 'x', 'p_keys', title='Shortest Path to Get All Keys', url='https://leetcode.com/problems/shortest-path-to-get-all-keys/', diff='Hard',
       statement='<p>A grid has a start @, walls #, keys a to f and locks A to F. A lock opens only with its key. Return the fewest moves to collect every key, or −1.</p>',
       example='["@.a..","###.#","b.A.B"]  →  8\n["@..aA","..B#.","....b"]  →  6\n["@Aa"]  →  -1',
       hint='Standing on a square with key a is different from standing there without it. Put the keys in the state as bits.',
       approach='<p>Breadth first search over states (row, column, keys held). Keys held is a bitmask of up to 6 bits, so there are at most R × C × 64 states. Skip locks without their key, set a bit when you step on a key, and stop when every bit is set.</p>',
       time='O(R × C × 2^K)', space='O(R × C × 2^K)')
t.leet(1293, 'x', 'p_eliminate', title='Shortest Path in a Grid with Obstacles Elimination', url='https://leetcode.com/problems/shortest-path-in-a-grid-with-obstacles-elimination/', diff='Hard',
       statement='<p>In a grid of 0s and 1s, you may walk through at most k cells with value 1. Return the fewest steps from the top left to the bottom right, or −1.</p>',
       example='[[0,0,0],[1,1,0],[0,0,0],[0,1,1],[0,0,0]], k = 1  →  6\n[[0,1,1],[1,1,1],[1,0,0]], k = 1  →  -1',
       hint='Arriving with more breaks left is a better situation. Make the number of breaks left part of the state.',
       approach='<p>Breadth first search over states (row, column, breaks left). Stepping onto a 1 lowers breaks left by one, and a negative count is not allowed. Breadth first search finds the fewest steps because every move costs one step.</p>',
       time='O(R × C × k)', space='O(R × C × k)')

# ---------------------------------------------------------------- page
PARTS = [
    dict(id='bipartite', emoji='🎨', title='Bipartite graphs and two colouring', html='''
<p>A school wants to split pupils into two teams so that no two friends who always argue end up on the same team. If every argument is an edge, the question is whether the graph is <b>bipartite</b>: can the nodes be split into two sides so every edge crosses between them? Paint one node blue, its neighbours orange, their neighbours blue again, and so on. If two neighbours ever need the same colour, the answer is no.</p>
<div class="viz" data-viz="pk" data-pk="ag2bip"></div>
<div class="c3" data-k="bipartite" data-label="Two colouring with breadth first search"></div>
<div class="tip">A graph is bipartite exactly when it has no cycle of odd length. A triangle, three people who all argue, can never be split into two teams.</div>
'''),
    dict(id='matching', emoji='🧸', title='Bipartite matching: give everyone a partner', html='''
<p>Four kids and three toys. Each kid is happy only with certain toys. How many kids can get a toy they like? That is <b>maximum bipartite matching</b>. Kuhn\'s algorithm takes the kids one by one. A kid takes a free toy if there is one. If not, the kid asks a toy\'s holder to <b>move</b> to another toy they like, and that holder may ask someone else in turn. Such a chain of moves is called an <b>augmenting path</b>, and each one adds one more happy kid.</p>
<div class="viz" data-viz="pk" data-pk="ag2match"></div>
<div class="c3" data-k="matching" data-label="Kuhn's augmenting paths"></div>
<div class="tw"><table class="jt"><tr><th>Algorithm</th><th>Time</th><th>Notes</th></tr>
<tr><td>Kuhn (augmenting paths)</td><td>O(V × E)</td><td>short and easy to write</td></tr>
<tr><td>Hopcroft-Karp</td><td>O(E √V)</td><td>many shortest augmenting paths at once</td></tr>
<tr><td>Max flow</td><td>depends on the flow method</td><td>source to kids, kids to toys, toys to sink, all capacity 1</td></tr></table></div>
<div class="exam">König\'s theorem: in a bipartite graph, the size of a maximum matching equals the size of a minimum vertex cover. Job assignment, exam seating and organ donor pairing are all matching problems.</div>
'''),
    dict(id='zero-one-bfs', emoji='⚖️', title='0-1 BFS: Dijkstra without a heap', html='''
<p>Some moves are free and some cost exactly 1, like walking through open rooms for free but paying one hammer hit to break each wall. Plain breadth first search assumes every move costs the same, so it gets this wrong. Dijkstra works, but needs a heap. <b>0-1 BFS</b> uses a deque instead: a free move goes to the <b>front</b>, a paid move goes to the <b>back</b>. The deque then always hands out the cheapest square first.</p>
<div class="viz" data-viz="pk" data-pk="ag201"></div>
<div class="c3" data-k="zeroone" data-label="Fewest walls to break with a deque"></div>
<div class="tip">It runs in O(V + E), faster than Dijkstra\'s O((V + E) log V). Use it whenever the only edge weights are 0 and 1.</div>
'''),
    dict(id='multi-source', emoji='🏥', title='Multi-source BFS: many starting points at once', html='''
<p>How far is every home from its <b>nearest</b> hospital? Running one search per hospital repeats a lot of work. Instead, put <b>all the hospitals</b> in the queue at distance 0 and run a single breadth first search. The search spreads out in rings from every hospital at the same speed, like ripples from several stones dropped in a pond at once. The first ring to reach a home comes from the nearest hospital.</p>
<div class="viz" data-viz="pk" data-pk="ag2multi"></div>
<div class="c3" data-k="multisource" data-label="Distance to the nearest hospital"></div>
<div class="tip">Rotting oranges, the distance to the nearest 0 in a matrix, and walls and gates are all this same pattern.</div>
'''),
    dict(id='state-space', emoji='🫗', title='BFS over states', html='''
<p>A graph does not need to be drawn on paper. With a 3 litre jug and a 5 litre jug, how do you measure exactly 4 litres? Each situation, such as (3 litres, 2 litres), is a <b>state</b>. Each action, such as filling, emptying or pouring, is an edge to a new state. Breadth first search over these states finds the fewest actions. The same idea solves puzzles, games and grid problems where position alone is not enough, such as "position plus keys held".</p>
<div class="viz" data-viz="pk" data-pk="ag2jugs"></div>
<div class="c3" data-k="statebfs" data-label="Water jugs as a state graph"></div>
<div class="warn">The number of states can explode. Count them before you start: rows × columns × 2<sup>keys</sup> is fine for 6 keys, but not for 30.</div>
'''),
    dict(id='two-sat', emoji='🧩', title='2-SAT: choices with "at least one of these two" rules', html='''
<p>You are planning a party. Rules: Ann or Ben must come. If Ann comes, Cat must come. Ben and Cat cannot both come. Each rule joins two yes or no choices with "or". This is <b>2-SAT</b>. Every rule (a or b) means two arrows: if not a then b, and if not b then a. Build this <b>implication graph</b> and find its strongly connected components. If some x and not x land in the same component, they force each other and there is no answer. Otherwise, an answer can be read from the component order.</p>
<div class="viz" data-viz="pk" data-pk="ag2sat"></div>
<div class="c3" data-k="twosat" data-label="2-SAT with an implication graph and Kosaraju"></div>
<span class="eq">(a ∨ b) &nbsp;⇒&nbsp; ¬a → b &nbsp;and&nbsp; ¬b → a</span>
<div class="exam">2-SAT runs in linear time. With three choices per rule, 3-SAT is NP-complete, as the P and NP chapter explains. That small step from two to three is where easy turns into hard.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Idea</th></tr>
<tr><td><a href="#lc785">785. Is Graph Bipartite?</a></td><td>Easy</td><td>two colouring</td></tr>
<tr><td><a href="#lc994">994. Rotting Oranges</a></td><td>Easy</td><td>multi-source BFS</td></tr>
<tr><td><a href="#lc886">886. Possible Bipartition</a></td><td>Medium</td><td>two colouring with DFS</td></tr>
<tr><td><a href="#lc1765">1765. Map of Highest Peak</a></td><td>Medium</td><td>multi-source BFS</td></tr>
<tr><td><a href="#lc2290">2290. Minimum Obstacle Removal to Reach Corner</a></td><td>Hard</td><td>0-1 BFS</td></tr>
<tr><td><a href="#lc1129">1129. Shortest Path with Alternating Colors</a></td><td>Hard</td><td>state is node plus colour</td></tr>
<tr><td><a href="#lc864">864. Shortest Path to Get All Keys</a></td><td>Expert</td><td>state is cell plus keys</td></tr>
<tr><td><a href="#lc1293">1293. Shortest Path in a Grid with Obstacles Elimination</a></td><td>Expert</td><td>state is cell plus breaks left</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));
  const pairs = (s, max) => String(s).split(',').map(p => p.trim()).filter(Boolean).map(p => p.split('-').map(x => Number(x.trim())));
  const pairsOk = (s, max, lim) => { const ps = String(s).split(',').filter(p => p.trim()); return ps.length >= 1 && ps.length <= lim && ps.every(p => { const m = p.trim().match(/^(\d+)\s*-\s*(\d+)$/); return m && +m[1] <= max && +m[2] <= max && m[1] !== m[2]; }); };
  const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

  /* ---------- two colouring ---------- */
  D.ag2bip = el => PK.widget(el, {
    title: 'Paint the graph with two colours', sub: 'Blue and orange take turns along every edge. A red edge joins two nodes that need the same colour, so the graph is not bipartite.',
    inputs: [{ k: 'e', label: 'Edges (a-b), nodes 0 to 7', type: 'text', val: '0-1, 1-2, 2-3, 3-0, 3-4, 4-5, 6-7', w: 260 }],
    random: () => { const s = new Set(); while (s.size < rnd(5, 9)) { const a = rnd(0, 7); let b = rnd(0, 7); if (a === b) continue; s.add(Math.min(a, b) + '-' + Math.max(a, b)); } return { e: [...s].join(', ') }; },
    check: v => (pairsOk(v.e, 7, 14) ? '' : 'Write 1 to 14 edges like 0-1, using nodes 0 to 7, with two different ends.'),
    frames: ({ e }) => {
      const E = pairs(e), n = 8, adj = Array.from({ length: n }, () => []), F = [];
      E.forEach(([a, b]) => { adj[a].push(b); adj[b].push(a); });
      const nodes = PK.ring([0, 1, 2, 3, 4, 5, 6, 7], 380, 250), col = new Array(n).fill(-1), ec = {};
      const nc = extra => Object.assign(Object.fromEntries(col.map((c, v) => [v, c === 0 ? 'sel' : c === 1 ? 'piv' : ''])), extra || {});
      const pic = extra => [{ t: 'graph', label: 'Blue side and orange side', w: 380, h: 250, nodes, edges: E, ncls: nc(extra), ecls: Object.assign({}, ec) }];
      F.push({ mood: 'think', msg: 'No colours yet. Start from the lowest node not yet painted.', vars: {}, layers: pic() });
      for (let s = 0; s < n; s++) {
        if (col[s] !== -1 || !adj[s].length) continue;
        col[s] = 0;
        F.push({ mood: 'work', msg: `Paint ${s} blue.`, vars: { blue: col.filter(c => c === 0).length, orange: col.filter(c => c === 1).length }, layers: pic({ [s]: 'sel' }) });
        const q = [s];
        for (let i = 0; i < q.length; i++) {
          const v = q[i];
          for (const w of adj[v]) {
            if (col[w] === -1) { col[w] = 1 - col[v]; ec[v + '-' + w] = 'yes'; q.push(w); F.push({ mood: 'work', msg: `${w} is next to ${v}, so it gets the other colour: ${col[w] ? 'orange' : 'blue'}.`, vars: { blue: col.filter(c => c === 0).length, orange: col.filter(c => c === 1).length }, layers: pic() }); }
            else if (col[w] === col[v]) {
              ec[v + '-' + w] = 'no';
              F.push({ mood: 'sad', fx: 'shake', msg: `Edge ${v}-${w}: both are ${col[v] ? 'orange' : 'blue'}. There is an odd cycle, so the graph is <b>not bipartite</b>.`, vars: {}, layers: pic({ [v]: 'no', [w]: 'no' }) });
              return F;
            }
          }
        }
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Every edge joins blue to orange, so the graph is <b>bipartite</b>. Blue: ${col.map((c, v) => (c === 0 ? v : null)).filter(x => x !== null).join(', ')}.`, vars: { blue: col.filter(c => c === 0).length, orange: col.filter(c => c === 1).length }, layers: pic() });
      return F;
    }
  });

  /* ---------- Kuhn matching ---------- */
  D.ag2match = el => PK.widget(el, {
    title: 'Every kid wants a toy', sub: 'Kids on the left, toys on the right. A kid takes a free toy, or asks the holder to move to another toy they like.',
    inputs: [{ k: 'l', label: 'Toys each kid likes (kids split by |)', type: 'text', val: '0 1 | 0 | 1 2 | 2', w: 230 }],
    random: () => ({ l: Array.from({ length: rnd(3, 5) }, () => { const s = new Set(); while (s.size < rnd(1, 2)) s.add(rnd(0, 3)); return [...s].join(' '); }).join(' | ') }),
    check: v => { const ks = String(v.l).split('|'); return ks.length >= 1 && ks.length <= 5 && ks.every(k => /^\s*[0-3](\s+[0-3])*\s*$/.test(k)) ? '' : 'Give up to 5 kids split by |, each with toys from 0 to 3, like 0 1 | 2.'; },
    frames: ({ l }) => {
      const likes = String(l).split('|').map(k => [...new Set(k.trim().split(/\s+/).map(Number))]), K = likes.length, T = 4, F = [];
      const owner = new Array(T).fill(-1);
      const h = Math.max(K, T) * 52 + 20;
      const nodes = likes.map((_, i) => ['k' + i, 90, 30 + i * 52, '🧒' + i]).concat(Array.from({ length: T }, (_, j) => ['t' + j, 310, 30 + j * 52, '🧸' + j]));
      const edges = []; likes.forEach((ts, i) => ts.forEach(t => edges.push(['k' + i, 't' + t])));
      const pic = (nc = {}, ec = {}) => { const e = {}; owner.forEach((k, t) => { if (k >= 0) e['k' + k + '-t' + t] = 'yes'; }); return [{ t: 'graph', label: 'Green lines are the current matches', w: 400, h, nodes, edges, r: 20, ncls: nc, ecls: Object.assign(e, ec) }]; };
      F.push({ mood: 'think', msg: 'Nobody has a toy yet.', vars: { happy: 0 }, layers: pic() });
      let happy = 0;
      for (let kid = 0; kid < K; kid++) {
        const seen = new Set(), trail = [];
        const tryKid = k => {
          for (const t of likes[k]) {
            if (seen.has(t)) continue;
            seen.add(t);
            if (owner[t] === -1) { trail.push(`toy ${t} is free`); owner[t] = k; return true; }
            trail.push(`toy ${t} is held by kid ${owner[t]}, ask kid ${owner[t]} to move`);
            if (tryKid(owner[t])) { owner[t] = k; return true; }
          }
          return false;
        };
        F.push({ mood: 'look', msg: `Kid ${kid} likes toy${likes[kid].length > 1 ? 's' : ''} ${likes[kid].join(' and ')}.`, vars: { happy }, layers: pic({ ['k' + kid]: 'look' }, Object.fromEntries(likes[kid].map(t => ['k' + kid + '-t' + t, 'look']))) });
        const ok = tryKid(kid);
        if (ok) happy++;
        F.push(ok
          ? { mood: 'happy', msg: `${cap(trail.join(', then '))}. Kid ${kid} gets a toy. That chain is an augmenting path.`, vars: { happy }, layers: pic({ ['k' + kid]: 'yes' }) }
          : { mood: 'sad', fx: 'shake', msg: `${cap(trail.join(', then '))}. Nobody can move, so kid ${kid} goes without.`, vars: { happy }, layers: pic({ ['k' + kid]: 'no' }) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Maximum matching: <b>${happy}</b> happy kid${happy === 1 ? '' : 's'}.`, vars: { happy }, layers: pic(Object.fromEntries(owner.filter(k => k >= 0).map(k => ['k' + k, 'win']))) });
      return F;
    }
  });

  /* ---------- 0-1 BFS ---------- */
  const gridOk = (s, re) => { const rows = String(s).split('/').map(r => r.trim()); return rows.length >= 2 && rows.length <= 5 && rows.every(r => r.length === rows[0].length && r.length >= 2 && r.length <= 6 && re.test(r)); };
  D.ag201 = el => PK.widget(el, {
    title: 'Break as few walls as you can', sub: 'Open squares cost 0, walls 🧱 cost 1. Free moves join the front of the deque, paid moves join the back.',
    inputs: [{ k: 'g', label: 'Grid rows split by /', type: 'text', val: '..#.. / ###.# / ...#. / .##..', w: 250 }],
    random: () => { const R = rnd(3, 4), C = rnd(4, 5); return { g: Array.from({ length: R }, (_, r) => Array.from({ length: C }, (_, c) => (r + c === 0 ? '.' : Math.random() < 0.4 ? '#' : '.')).join('')).join(' / ') }; },
    check: v => (gridOk(v.g, /^[.#]+$/) ? '' : 'Give 2 to 5 rows of equal length (2 to 6), using . for open and # for wall, split by /.'),
    frames: ({ g }) => {
      const rows = String(g).split('/').map(r => r.trim()), R = rows.length, C = rows[0].length, F = [];
      const cost = Array.from({ length: R }, () => new Array(C).fill(Infinity));
      cost[0][0] = 0;
      const dq = [[0, 0]];
      const pic = (hi = {}) => { const cls = {}; rows.forEach((row, r) => [...row].forEach((ch, c) => { if (ch === '#') cls[r + ',' + c] = 'piv'; })); return [
        { t: 'grid', label: 'Walls broken to reach each square', rows: cost.map((row, r) => row.map((x, c) => (x === Infinity ? (rows[r][c] === '#' ? '🧱' : '·') : (rows[r][c] === '#' ? '🧱' + x : x)))), cls: Object.assign(cls, hi), sq: true },
        { t: 'row', label: 'Deque (front on the left)', cells: dq.map(([r, c]) => `${r},${c}`), idx: false }]; };
      F.push({ mood: 'think', msg: 'Start in the top left corner with 0 walls broken.', vars: { popped: 0 }, layers: pic({ '0,0': 'look' }) });
      let pops = 0;
      while (dq.length && pops < 40) {
        const [r, c] = dq.shift(); pops++;
        const added = [];
        for (const [dr, dc] of DIRS) {
          const nr = r + dr, nc = c + dc;
          if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
          const w = rows[nr][nc] === '#' ? 1 : 0;
          if (cost[r][c] + w < cost[nr][nc]) { cost[nr][nc] = cost[r][c] + w; if (w) dq.push([nr, nc]); else dq.unshift([nr, nc]); added.push(`${nr},${nc} ${w ? 'to the back' : 'to the front'}`); }
        }
        F.push({ mood: 'work', msg: `Take ${r},${c} (cost ${cost[r][c]}). ${added.length ? 'Better routes: ' + added.join(', ') + '.' : 'No better routes from here.'}`, vars: { popped: pops, deque: dq.length }, layers: pic({ [r + ',' + c]: 'look' }) });
      }
      const ans = cost[R - 1][C - 1];
      F.push({ mood: 'wow', fx: 'rain', msg: `The bottom right corner needs <b>${ans}</b> wall${ans === 1 ? '' : 's'} broken.`, vars: { answer: ans }, layers: pic({ [(R - 1) + ',' + (C - 1)]: 'win' }) });
      return F;
    }
  });

  /* ---------- multi-source BFS ---------- */
  D.ag2multi = el => PK.widget(el, {
    title: 'Ripples from every hospital at once', sub: 'All hospitals start in the queue at distance 0. Each ring of the search is one step further from the nearest hospital.',
    inputs: [{ k: 'g', label: 'Town rows split by / (H = hospital)', type: 'text', val: 'H.... / ..... / ....H / .....', w: 250 }],
    random: () => { const R = rnd(3, 5), C = rnd(4, 6), rows = Array.from({ length: R }, () => new Array(C).fill('.')); for (let k = 0; k < rnd(1, 3); k++) rows[rnd(0, R - 1)][rnd(0, C - 1)] = 'H'; return { g: rows.map(r => r.join('')).join(' / ') }; },
    check: v => (gridOk(v.g, /^[.H]+$/) && /H/.test(v.g) ? '' : 'Give 2 to 5 rows of equal length (2 to 6) using . and H, with at least one H, split by /.'),
    frames: ({ g }) => {
      const rows = String(g).split('/').map(r => r.trim()), R = rows.length, C = rows[0].length, F = [];
      const dist = Array.from({ length: R }, () => new Array(C).fill(-1));
      let ring = [];
      rows.forEach((row, r) => [...row].forEach((ch, c) => { if (ch === 'H') { dist[r][c] = 0; ring.push([r, c]); } }));
      const pic = cur => [{ t: 'grid', label: 'Steps to the nearest hospital', rows: dist.map((row, r) => row.map((x, c) => (rows[r][c] === 'H' ? '🏥' : x < 0 ? '🏠' : x))), cls: Object.fromEntries(cur.map(([r, c]) => [r + ',' + c, 'look'])), sq: true }];
      F.push({ mood: 'think', msg: `${ring.length} hospital${ring.length > 1 ? 's' : ''} start${ring.length > 1 ? '' : 's'} in the queue together at distance 0.`, vars: { ring: 0 }, layers: pic(ring) });
      let d = 0;
      while (ring.length) {
        const next = [];
        for (const [r, c] of ring) for (const [dr, dc] of DIRS) { const nr = r + dr, nc = c + dc; if (nr >= 0 && nr < R && nc >= 0 && nc < C && dist[nr][nc] === -1) { dist[nr][nc] = d + 1; next.push([nr, nc]); } }
        if (!next.length) break;
        d++;
        F.push({ mood: 'work', msg: `Ring ${d}: ${next.length} home${next.length > 1 ? 's are' : ' is'} reached for the first time, so they are ${d} step${d > 1 ? 's' : ''} from their nearest hospital.`, vars: { ring: d }, layers: pic(next) });
        ring = next;
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Done with one search. The farthest home is <b>${d}</b> step${d === 1 ? '' : 's'} from a hospital.`, vars: { farthest: d }, layers: pic(ring) });
      return F;
    }
  });

  /* ---------- water jugs ---------- */
  D.ag2jugs = el => PK.widget(el, {
    title: 'Measure water with two jugs', sub: 'Each pair of amounts is a state. Fill, empty or pour are the moves. Breadth first search finds the fewest moves.',
    inputs: [{ k: 'a', label: 'Jug A', type: 'num', val: 3, min: 1, max: 9 }, { k: 'b', label: 'Jug B', type: 'num', val: 5, min: 1, max: 9 }, { k: 'g', label: 'Goal', type: 'num', val: 4, min: 1, max: 9 }],
    random: () => { const a = rnd(2, 7), b = rnd(a + 1, 9); return { a, b, g: rnd(1, b) }; },
    check: v => ([v.a, v.b, v.g].every(x => Number.isInteger(x) && x >= 1 && x <= 9) && v.g <= Math.max(v.a, v.b) ? '' : 'Use whole numbers from 1 to 9, and a goal no bigger than the larger jug.'),
    frames: ({ a, b, g }) => {
      const A = +a, B = +b, G = +g, F = [], key = (x, y) => x + ',' + y, came = new Map([[key(0, 0), null]]);
      let layer = [[0, 0]], found = null, depth = 0;
      const jugs = (x, y, cls = {}) => ({ t: 'bars', label: `Jug A holds ${x} of ${A}, jug B holds ${y} of ${B}`, vals: [x, y], max: Math.max(A, B), cls });
      F.push({ mood: 'think', msg: `Start with both jugs empty. Goal: exactly ${G} litre${G > 1 ? 's' : ''} in one jug.`, vars: { states: 1 }, layers: [jugs(0, 0)] });
      while (layer.length && !found) {
        const next = [];
        for (const [x, y] of layer) {
          if (x === G || y === G) { found = [x, y]; break; }
          const ab = Math.min(x, B - y), ba = Math.min(y, A - x);
          for (const s of [[A, y], [x, B], [0, y], [x, 0], [x - ab, y + ab], [x + ba, y - ba]]) if (!came.has(key(...s))) { came.set(key(...s), [x, y]); next.push(s); }
        }
        if (found || !next.length) break;
        depth++;
        F.push({ mood: 'work', msg: `After ${depth} move${depth > 1 ? 's' : ''}, ${next.length} new state${next.length > 1 ? 's' : ''}: ${next.map(([x, y]) => `(${x},${y})`).join(' ')}.`, vars: { states: came.size, moves: depth }, layers: [{ t: 'row', label: `New states at distance ${depth}`, cells: next.map(([x, y]) => `${x},${y}`), idx: false }] });
        layer = next;
      }
      if (!found) for (const [x, y] of layer) if (x === G || y === G) found = [x, y];
      if (!found) { F.push({ mood: 'sad', fx: 'shake', msg: `Every reachable state was tried, ${came.size} in all, and none holds ${G}. It cannot be done with these jugs.`, vars: { states: came.size }, layers: [jugs(0, 0)] }); return F; }
      const path = []; for (let s = found; s; s = came.get(key(...s))) path.push(s); path.reverse();
      path.forEach(([x, y], i) => { if (i) F.push({ mood: 'happy', msg: `Move ${i}: (${path[i - 1].join(',')}) becomes (${x},${y}).`, vars: { move: i }, layers: [jugs(x, y, i === path.length - 1 ? { [x === G ? 0 : 1]: 'win' } : {})] }); });
      F.push({ mood: 'wow', fx: 'rain', msg: `Goal reached in <b>${path.length - 1}</b> move${path.length === 2 ? '' : 's'}: ${path.map(s => `(${s.join(',')})`).join(' → ')}.`, vars: { moves: path.length - 1, states: came.size }, layers: [jugs(found[0], found[1], { [found[0] === G ? 0 : 1]: 'win' })] });
      return F;
    }
  });

  /* ---------- 2-SAT ---------- */
  D.ag2sat = el => PK.widget(el, {
    title: 'Party rules as arrows', sub: 'Each rule "a or b" adds two arrows: not a → b and not b → a. If x and not x sit in one group of nodes that reach each other, the rules clash.',
    inputs: [{ k: 'c', label: 'Rules, ! means not', type: 'text', val: 'A|B, !A|C, !B|!C', w: 220 }],
    random: () => { const L = () => (Math.random() < 0.5 ? '!' : '') + 'ABC'[rnd(0, 2)]; return { c: Array.from({ length: rnd(2, 5) }, () => L() + '|' + L()).join(', ') }; },
    check: v => { const cs = String(v.c).split(',').filter(x => x.trim()); return cs.length >= 1 && cs.length <= 6 && cs.every(x => /^\s*!?[A-D]\s*\|\s*!?[A-D]\s*$/.test(x)) ? '' : 'Write 1 to 6 rules like A|B or !A|C, using A to D.'; },
    frames: ({ c }) => {
      const cls = String(c).split(',').filter(x => x.trim()).map(x => x.split('|').map(s => s.trim()));
      const vars = [...new Set(cls.flat().map(s => s.replace('!', '')))].sort(), n = vars.length, N = 2 * n, F = [];
      const id = s => 2 * vars.indexOf(s.replace('!', '')) + (s[0] === '!' ? 1 : 0), name = i => (i % 2 ? '¬' : '') + vars[i >> 1];
      const ids = Array.from({ length: N }, (_, i) => i), nodes = PK.ring(ids, 380, 260, ids.map(name));
      const g = ids.map(() => []), rg = ids.map(() => []), edges = [], has = new Set();
      const arrow = (x, y) => { if (has.has(x + '-' + y)) return; has.add(x + '-' + y); g[x].push(y); rg[y].push(x); edges.push([x, y]); };
      const pic = (nc = {}, ec = {}) => [{ t: 'graph', label: 'Implication graph', w: 380, h: 260, dir: true, nodes, edges: edges.slice(), ncls: nc, ecls: ec }];
      F.push({ mood: 'think', msg: `${n} choice${n > 1 ? 's' : ''}, so ${N} nodes: each choice and its opposite.`, vars: { rules: cls.length }, layers: pic() });
      for (const [p, q] of cls) {
        const a = id(p), b = id(q);
        arrow(a ^ 1, b); arrow(b ^ 1, a);
        F.push({ mood: 'work', msg: `Rule ${p.replace('!', '¬')} or ${q.replace('!', '¬')}: if ${name(a ^ 1)} then ${name(b)}, and if ${name(b ^ 1)} then ${name(a)}.`, vars: { arrows: edges.length }, layers: pic({ [a ^ 1]: 'look', [b]: 'yes', [b ^ 1]: 'look', [a]: 'yes' }, { [(a ^ 1) + '-' + b]: 'yes', [(b ^ 1) + '-' + a]: 'yes' }) });
      }
      const order = [], seen = new Array(N).fill(false), comp = new Array(N).fill(-1);
      const d1 = v => { seen[v] = true; g[v].forEach(w => { if (!seen[w]) d1(w); }); order.push(v); };
      const d2 = (v, k) => { comp[v] = k; rg[v].forEach(w => { if (comp[w] < 0) d2(w, k); }); };
      ids.forEach(v => { if (!seen[v]) d1(v); });
      let k = 0; for (let i = N - 1; i >= 0; i--) if (comp[order[i]] < 0) d2(order[i], k++);
      const pal = ['sel', 'piv', 'mv', 'look', 'cur', 'done', 'yes', 'win'];
      F.push({ mood: 'look', msg: `Kosaraju finds ${k} strongly connected group${k > 1 ? 's' : ''}. Nodes in one group force each other.`, vars: { groups: k }, layers: pic(Object.fromEntries(ids.map(v => [v, pal[comp[v] % pal.length]]))) });
      const bad = vars.findIndex((_, i) => comp[2 * i] === comp[2 * i + 1]);
      if (bad >= 0) { F.push({ mood: 'sad', fx: 'shake', msg: `${vars[bad]} and ¬${vars[bad]} are in the same group, so each forces the other. <b>No way</b> to follow every rule.`, vars: { groups: k }, layers: pic({ [2 * bad]: 'no', [2 * bad + 1]: 'no' }) }); return F; }
      const val = vars.map((_, i) => comp[2 * i] > comp[2 * i + 1]);
      F.push({ mood: 'wow', fx: 'rain', msg: `No clash. Pick each choice from the later group: <b>${vars.map((v, i) => `${v} ${val[i] ? 'yes' : 'no'}`).join(', ')}</b>. Every rule holds.`, vars: Object.fromEntries(vars.map((v, i) => [v, val[i] ? 'yes' : 'no'])), layers: pic(Object.fromEntries(ids.map(v => [v, (v % 2 === 0) === val[v >> 1] ? 'win' : '']))) });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Smarter searches: colours, partners, deques and states',
    'panels': [
        {'s': [['e', '🎨'], ['t', '2 colours', {'b': 1}]], 'h': 'Bipartite', 't': 'No odd cycle.', 'more': 'Blue, orange, blue…'},
        {'s': [['e', '🧸'], ['t', 'augment', {'b': 1}]], 'h': 'Matching', 't': 'Ask holders to move.', 'more': 'Kuhn, Hopcroft-Karp.'},
        {'s': [['e', '⚖️'], ['t', 'deque', {'b': 1}]], 'h': '0-1 BFS', 't': '0 front, 1 back.', 'more': 'No heap needed.'},
        {'s': [['e', '🫗'], ['t', 'state', {'b': 1}]], 'h': 'State BFS', 't': 'Node plus extra facts.', 'more': 'Keys, colours, breaks.'},
    ],
    'remember': 'When a plain search is not enough, change what a node means: add a colour, a deque, several starts or extra facts to the state.',
}

REAL = [
    ['💼', 'Job and seat assignment', 'Matching workers to shifts, students to project slots and donors to patients in kidney exchange programmes uses bipartite matching.'],
    ['🚑', 'Emergency planning', 'Cities find how far every street is from its nearest fire station with one multi-source search.'],
    ['🔧', 'Software builds and settings', 'Tools that check whether a set of yes or no options can all be satisfied, such as package version choices, use 2-SAT and its harder relatives.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to advanced graphs, part two. You will split graphs into two sides, give everyone a partner with matching, search with a deque when moves cost zero or one, start from many places at once, search over states instead of places, and solve rule puzzles with 2-SAT.'},
    {'id': 'bipartite', 'h': 'Bipartite', 'en': 'A graph is bipartite when its nodes split into two sides with every edge crossing between them. Paint neighbours in alternating colours. If two neighbours need the same colour, there is an odd cycle and the answer is no.'},
    {'id': 'matching', 'h': 'Matching', 'en': 'In bipartite matching, each kid takes a free toy, or asks the toy\'s holder to move to another toy they like. Each successful chain of moves is an augmenting path and adds one more happy kid.'},
    {'id': 'zero-one-bfs', 'h': '0-1 BFS', 'en': 'When every move costs zero or one, use a deque. Free moves go to the front and paid moves go to the back, so the cheapest square always comes out first. It gives Dijkstra\'s answer in linear time.'},
    {'id': 'multi-source', 'h': 'Multi-source', 'en': 'To find the distance to the nearest of many sources, put all of them in the queue at distance zero and run one breadth first search. The first ring to reach a cell comes from the nearest source.'},
    {'id': 'state-space', 'h': 'States', 'en': 'Sometimes a node is a whole situation, like the water in two jugs or a position plus the keys you hold. Breadth first search over these states finds the fewest moves, as long as the number of states stays small.'},
    {'id': 'two-sat', 'h': '2-SAT', 'en': 'Each rule a or b becomes two arrows: not a forces b, and not b forces a. Find the strongly connected components. If a choice and its opposite share a component, the rules clash. Otherwise read the answer from the component order.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode problems, from checking whether a graph is bipartite to collecting every key. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each problem, ask what a node really is, how much each move costs, and where the search should start. The right answers point to the right search.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'When is a graph bipartite?', 'o': ['When it is connected', 'When its nodes split into two sides with every edge crossing between them', 'When it has no cycles', 'When every node has two edges'], 'a': 1, 'hint': 'Two teams, every edge between them.', 'why': 'That is the definition. Trees are bipartite, and so is any graph without odd cycles.'},
    {'lv': 'e', 'q': 'Which small graph is never bipartite?', 'o': ['A path of 3 nodes', 'A triangle', 'A square', 'A single edge'], 'a': 1, 'hint': 'Try to two colour it.', 'why': 'A triangle is an odd cycle, so two of its nodes must share a colour.'},
    {'lv': 'e', 'q': 'In multi-source BFS, what goes in the queue first?', 'o': ['Only one source', 'All sources, at distance 0', 'The farthest cell', 'Nothing'], 'a': 1, 'hint': 'Ripples from every stone.', 'why': 'Starting together makes each cell\'s first visit come from its nearest source.'},
    {'lv': 'e', 'q': 'In 0-1 BFS, where does a move of cost 0 go?', 'o': ['To the back of the deque', 'To the front of the deque', 'Into a heap', 'It is skipped'], 'a': 1, 'hint': 'It costs nothing extra.', 'why': 'A cost 0 move keeps the same distance, so it must come out before anything farther.'},
    {'lv': 'm', 'q': 'What is an augmenting path in matching?', 'o': ['Any path in the graph', 'A chain of moves that frees a partner and adds one match', 'A cycle', 'The longest path'], 'a': 1, 'hint': 'Each one makes one more kid happy.', 'why': 'It alternates between unmatched and matched edges and ends at a free node, so flipping it adds one match.'},
    {'lv': 'm', 'q': 'Why does plain BFS fail when some moves cost 0 and others cost 1?', 'o': ['It is too slow', 'It assumes every move costs the same, so it may settle a cell too early', 'It cannot use grids', 'It always works'], 'a': 1, 'hint': 'BFS counts moves, not cost.', 'why': 'A route with more free moves can be cheaper than one with fewer moves, which plain BFS cannot see.'},
    {'lv': 'm', 'q': 'For Shortest Path to Get All Keys with 4 keys, what is a state?', 'o': ['The cell only', 'The cell and the set of keys held', 'The number of steps', 'The keys only'], 'a': 1, 'hint': 'Being somewhere with a key is not the same as without it.', 'why': 'The keys change which doors open, so they belong in the state.'},
    {'lv': 'm', 'q': 'The rule (A or B) becomes which two arrows in 2-SAT?', 'o': ['A → B and B → A', '¬A → B and ¬B → A', 'A → ¬B and B → ¬A', '¬A → ¬B'], 'a': 1, 'hint': 'If one part is false, the other must be true.', 'why': 'If A is false, B must hold, and if B is false, A must hold.'},
    {'lv': 'h', 'q': 'When does a 2-SAT instance have no solution?', 'o': ['When there are many rules', 'When some x and ¬x lie in the same strongly connected component', 'When the graph has a cycle', 'When a variable appears twice'], 'a': 1, 'hint': 'They would force each other.', 'why': 'x would imply ¬x and ¬x would imply x, which is impossible.'},
    {'lv': 'h', 'q': 'What is the running time of Kuhn\'s matching algorithm?', 'o': ['O(V + E)', 'O(V × E)', 'O(E log V)', 'O(2^V)'], 'a': 1, 'hint': 'One search per left node.', 'why': 'Each of the V left nodes runs one depth first search of O(E).'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'from collections import deque\nd = deque([5])\nd.appendleft(3)\nd.append(9)\nprint(d.popleft(), d.popleft())', 'o': ['5 3', '3 5', '3 9', '9 5'], 'a': 1, 'hint': 'appendleft puts 3 in front of 5.', 'why': 'The deque is 3, 5, 9, so the first two taken from the left are 3 and 5.'},
    {'lv': 'h', 'q': 'A grid is 50 by 50 and you hold up to 6 keys. How many states can BFS visit at most?', 'o': ['2,500', '160,000', '15,000', '64'], 'a': 1, 'hint': 'cells × 2^keys.', 'why': '2,500 × 64 = 160,000 states.'},
    {'lv': 'x', 'q': 'What does König\'s theorem say for bipartite graphs?', 'o': ['Every graph has a perfect matching', 'Maximum matching size equals minimum vertex cover size', 'Matching is NP-hard', 'Colouring needs 3 colours'], 'a': 1, 'hint': 'Two numbers that are always equal.', 'why': 'In bipartite graphs, the largest matching and the smallest vertex cover have the same size.'},
    {'lv': 'x', 'q': 'Why is 2-SAT easy while 3-SAT is NP-complete?', 'o': ['3-SAT has more variables', 'A rule with two parts becomes simple arrows, but three parts cannot be written as single implications', '2-SAT uses less memory', 'They are equally hard'], 'a': 1, 'hint': 'Think about what "if not a then b" can express.', 'why': 'With three parts, "not a" only forces "b or c", which is not a single arrow, so the graph trick breaks.'},
    {'lv': 'x', 'q': 'How does Hopcroft-Karp beat Kuhn\'s algorithm?', 'o': ['It uses a heap', 'It finds many shortest augmenting paths in each phase, giving O(E √V)', 'It colours the graph first', 'It skips some kids'], 'a': 1, 'hint': 'Batches of paths.', 'why': 'Each phase uses BFS to find path lengths and DFS to take many disjoint shortest paths, and only O(√V) phases are needed.'},
    {'lv': 'x', 'q': 'In Kosaraju\'s 2-SAT answer, x is set true when…', 'o': ['comp[x] < comp[¬x]', 'comp[x] > comp[¬x], meaning x comes later in topological order', 'x appears first in the rules', 'always'], 'a': 1, 'hint': 'Choose the literal that cannot lead to its opposite.', 'why': 'Picking the later component means nothing chosen can force the opposite literal.'},
]

CALC = [
    {'lv': 'e', 'q': 'A cycle has 6 nodes. Is it bipartite? Answer yes or no.', 'ans': 'yes', 'hint': 'Is 6 odd?', 'steps': ['An even cycle alternates blue and orange all the way round.']},
    {'lv': 'e', 'q': 'Hospitals at two corners of a 1 × 5 street: H...H. How far is the middle home from the nearest hospital?', 'ans': '2', 'hint': 'The middle is position 2.', 'steps': ['Positions 0 and 4 are hospitals.', 'Position 2 is 2 steps from both.']},
    {'lv': 'm', 'q': 'With a 3 litre and a 5 litre jug, how many moves at least to get 4 litres?', 'ans': '6', 'hint': 'Fill 5, pour into 3, …', 'steps': ['(0,5) → (3,2) → (0,2) → (2,0) → (2,5) → (3,4)', 'Six moves.']},
    {'lv': 'm', 'q': 'Kids like toys: kid 0 likes {0, 1}, kid 1 likes {0}, kid 2 likes {1}. What is the largest matching?', 'ans': '2', 'hint': 'Toys 0 and 1 are wanted by three kids.', 'steps': ['Only two toys are ever liked, so at most 2.', 'kid 1 → toy 0 and kid 0 or 2 → toy 1 gives 2.']},
    {'lv': 'h', 'q': 'A 2-SAT instance has 50 variables and 200 rules. How many nodes and arrows does its implication graph have?', 'ans': '100 nodes and 400 arrows', 'hint': 'Two nodes per variable, two arrows per rule.', 'steps': ['<span class="eq">2 × 50 = 100 nodes</span>', '<span class="eq">2 × 200 = 400 arrows</span>']},
    {'lv': 'h', 'q': 'A grid has 1,000 cells and each step may break walls with k = 5 breaks allowed. How many states at most?', 'ans': '6000', 'hint': 'Breaks left can be 0 to 5.', 'steps': ['<span class="eq">1,000 × 6 = 6,000</span>']},
    {'lv': 'x', 'q': 'Kuhn\'s algorithm with 100 left nodes and 1,000 edges does at most how many edge visits?', 'ans': '100000', 'hint': 'V × E.', 'steps': ['<span class="eq">100 × 1,000 = 100,000</span>']},
    {'lv': 'x', 'q': 'Rules A|B and !A|!B. How many solutions are there?', 'ans': '2', 'hint': 'Exactly one of A and B is true.', 'steps': ['A yes B no works.', 'A no B yes works.', 'Both yes or both no breaks a rule.']},
]

TALK = {
    'bipartite': 'A school wants to split pupils into two teams so that no two pupils who always argue are on the same team. Draw every argument as an edge. The teams exist exactly when the graph is bipartite. Here is how to check. Paint any pupil blue. Everyone next to them must be orange. Everyone next to those must be blue again. Breadth first search does this painting ring by ring. If we ever find an edge whose two ends need the same colour, the answer is no. That always happens when there is a cycle with an odd number of nodes, like a triangle of three pupils who all argue. If the graph has several separate parts, start a fresh painting in each part. In the animation, add the edge one to three and watch it turn red.',
    'matching': 'Four kids and three toys, and each kid likes only some of the toys. How many kids can go home happy? This is maximum bipartite matching. Kuhn\'s algorithm takes the kids in turn. If a toy the kid likes is free, the kid takes it. If every liked toy is taken, the kid asks one holder to move to another toy that holder likes. That holder may ask someone else, and so on. If the chain of moves ends at a free toy, everyone shifts along and one more kid is happy. That chain is called an augmenting path. If no chain works, the kid goes without. Hopcroft and Karp made this faster by finding many shortest chains at once. Matching assigns jobs, seats, rooms and even organ donors.',
    'zero-one-bfs': 'Imagine walking through a building where open rooms are free to cross, but walls cost one hammer hit each. We want the fewest hits to reach the far corner. Plain breadth first search counts moves, not hits, so it can be wrong. Dijkstra\'s algorithm would work, but it needs a heap. There is a neater way when every cost is zero or one. Use a deque, a line you can join at either end. When a move is free, put the new square at the front, because it is just as cheap as the current one. When a move costs one, put it at the back. The deque then always hands out the cheapest square next, just like Dijkstra, but in linear time. In the animation, watch free squares jump to the front of the line.',
    'multi-source': 'Suppose a town wants to know how far every home is from its nearest hospital. We could run a search from each hospital and keep the smallest distance, but that repeats a lot of work. Instead, put every hospital in the queue at the very start, all at distance zero, and run just one breadth first search. The search spreads out in rings, one step at a time, from all the hospitals together, like ripples from several stones dropped into a pond at once. When a ring reaches a home for the first time, that ring came from the closest hospital, so its distance is the answer. LeetCode problems such as rotting oranges and the map of highest peak are exactly this idea.',
    'state-space': 'A graph does not have to be a map. Picture a three litre jug and a five litre jug, and you need exactly four litres. Each situation, like three litres in one jug and two in the other, is a node, called a state. Each action, such as filling a jug, emptying it, or pouring one into the other, is an edge. Now breadth first search over these states finds the fewest actions. With three and five, it takes six moves. The same idea solves grid problems where your position is not the whole story. Collecting keys, carrying a limited number of wall breaks, or remembering the colour of the last edge all go into the state. Just count the states first, so the search stays small.',
    'two-sat': 'Planning a party comes with rules. Ann or Ben must come. If Ann comes, Cat must come. Ben and Cat cannot both come. Every rule joins two yes or no choices with or, and that problem is called 2-SAT. Here is the trick. A rule a or b means: if a is false, b must be true, and if b is false, a must be true. So each rule adds two arrows to a graph whose nodes are every choice and its opposite. Now find the strongly connected components, the groups of nodes that reach each other. If a choice and its opposite land in the same group, each forces the other, and the rules clash. Otherwise, choose each value from the group that comes later in the order, and every rule holds.',
    'leetcode': 'Here are eight LeetCode problems for this chapter. The easy ones are is graph bipartite, which paints neighbours in two colours, and rotting oranges, a search that starts from every rotten orange at once. The medium ones are possible bipartition, two colouring with a depth first search, and the map of highest peak, a multi-source search from all the water. The hard ones are minimum obstacle removal, which is zero one breadth first search with a deque, and the shortest path with alternating colours, where the state is a node plus the last colour. The expert ones are collecting all the keys, where the state holds the keys as bits, and the grid with obstacle elimination, where the state holds how many breaks are left. Every solution comes in four languages.',
}

T = t.finish({
    'slug': 'advanced-graphs-2', 'title': 'Advanced Graphs 2', 'short': 'Advanced graphs 2', 'emoji': '🧩', 'topic': 'advanced-graphs-2', 'prefix': 'dsaag2',
    'module': ('🌳', 'Trees and graphs'),
    'lead': 'Search smarter. Split a graph into two sides, give everyone a partner with bipartite matching, find cheapest paths with a deque when moves cost 0 or 1, start from many places at once, search over states instead of places, and solve rule puzzles with 2-SAT.',
    'desc': 'More advanced graph algorithms in DSA: bipartite graphs and two colouring, maximum bipartite matching with Kuhn and Hopcroft-Karp, 0-1 BFS with a deque, multi-source BFS, BFS over states and 2-SAT with an implication graph, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 30,
    'summary': 'Two colouring and odd cycles, maximum bipartite matching with augmenting paths, 0-1 BFS, multi-source BFS, breadth first search over states and 2-SAT through strongly connected components. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['bipartite graph', 'two colouring', 'odd cycle', 'bipartite matching', 'kuhn algorithm', 'hopcroft karp', 'augmenting path', 'konig theorem', '0-1 bfs', 'deque bfs', 'multi-source bfs', 'state space search', 'water jug problem', '2-sat', 'implication graph', 'rotting oranges', 'shortest path to get all keys'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('advanced-graphs', 'advanced-graphs', '🧭 Advanced graphs'),
    'next': ('greedy', 'greedy', '🪙 Greedy algorithms'),
})
