# Game theory for DSA: winning and losing positions, Nim and XOR, Sprague-Grundy numbers, minimax,
# alpha-beta pruning and optimal play DP when both players take from the ends.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('winlose', py=r'''
N, TAKE = 12, 3                              # take 1, 2 or 3 stones, whoever takes the last stone wins
win = [False] * (N + 1)                      # win[i]: the player to move with i stones can force a win
for i in range(1, N + 1):
    # a position is winning if some move leaves the other player in a losing position
    win[i] = any(not win[i - k] for k in range(1, TAKE + 1) if k <= i)
print("W/L:", "".join("W" if w else "L" for w in win))
print("losing positions:", [i for i in range(N + 1) if not win[i]])
for start in [10, 12]:
    good = [k for k in range(1, TAKE + 1) if k <= start and not win[start - k]]
    print(f"{start} stones:", f"take {good[0]} to leave {start - good[0]}" if good else "every move loses against perfect play")
''', js=r'''
const N = 12, TAKE = 3;                       // take 1, 2 or 3 stones, whoever takes the last stone wins
const win = new Array(N + 1).fill(false);     // win[i]: the player to move with i stones can force a win
for (let i = 1; i <= N; i++)
  for (let k = 1; k <= TAKE && k <= i; k++)
    if (!win[i - k]) win[i] = true;           // some move leaves the other player losing
console.log("W/L:", win.map(w => (w ? "W" : "L")).join(""));
console.log("losing positions:", `[${win.map((w, i) => (w ? -1 : i)).filter(i => i >= 0).join(", ")}]`);
for (const start of [10, 12]) {
  const good = [];
  for (let k = 1; k <= TAKE && k <= start; k++) if (!win[start - k]) good.push(k);
  console.log(`${start} stones:`, good.length ? `take ${good[0]} to leave ${start - good[0]}` : "every move loses against perfect play");
}
''', java=r'''
import java.util.*;

public class WinLose {
    public static void main(String[] args) {
        int N = 12, TAKE = 3;                        // take 1, 2 or 3 stones, whoever takes the last wins
        boolean[] win = new boolean[N + 1];          // win[i]: the player to move with i stones can win
        for (int i = 1; i <= N; i++)
            for (int k = 1; k <= TAKE && k <= i; k++)
                if (!win[i - k]) win[i] = true;      // some move leaves the other player losing
        StringBuilder sb = new StringBuilder();
        List<Integer> lose = new ArrayList<>();
        for (int i = 0; i <= N; i++) { sb.append(win[i] ? "W" : "L"); if (!win[i]) lose.add(i); }
        System.out.println("W/L: " + sb);
        System.out.println("losing positions: " + lose);
        for (int start : new int[]{10, 12}) {
            int good = -1;
            for (int k = 1; k <= TAKE && k <= start; k++) if (!win[start - k]) { good = k; break; }
            System.out.println(start + " stones: " + (good > 0 ? "take " + good + " to leave " + (start - good) : "every move loses against perfect play"));
        }
    }
}
''', ts=r'''
const N: number = 12, TAKE: number = 3;       // take 1, 2 or 3 stones, whoever takes the last stone wins
const win: boolean[] = new Array(N + 1).fill(false);   // win[i]: the player to move can force a win
for (let i = 1; i <= N; i++)
  for (let k = 1; k <= TAKE && k <= i; k++)
    if (!win[i - k]) win[i] = true;           // some move leaves the other player losing
console.log("W/L:", win.map(w => (w ? "W" : "L")).join(""));
console.log("losing positions:", `[${win.map((w, i) => (w ? -1 : i)).filter(i => i >= 0).join(", ")}]`);
for (const start of [10, 12]) {
  const good: number[] = [];
  for (let k = 1; k <= TAKE && k <= start; k++) if (!win[start - k]) good.push(k);
  console.log(`${start} stones:`, good.length ? `take ${good[0]} to leave ${start - good[0]}` : "every move loses against perfect play");
}
''')

t.code('nim', py=r'''
piles = [3, 4, 5]
x = 0
for p in piles:
    x ^= p                                   # the nim sum: XOR of all pile sizes
print("piles:", piles, " nim sum:", x)
if x == 0:
    print("nim sum 0: the player to move loses against perfect play")
else:
    for i, p in enumerate(piles):
        if p ^ x < p:                        # this pile can shrink to p ^ x, making the nim sum 0
            print(f"winning move: pile {i} from {p} down to {p ^ x}")
            piles[i] = p ^ x
            break
    check = 0
    for p in piles:
        check ^= p
    print("after the move:", piles, " nim sum:", check)
''', js=r'''
const piles = [3, 4, 5];
let x = 0;
for (const p of piles) x ^= p;                // the nim sum: XOR of all pile sizes
console.log("piles:", `[${piles.join(", ")}]`, " nim sum:", x);
if (x === 0) console.log("nim sum 0: the player to move loses against perfect play");
else {
  for (let i = 0; i < piles.length; i++) {
    const p = piles[i];
    if ((p ^ x) < p) {                        // this pile can shrink to p ^ x, making the nim sum 0
      console.log(`winning move: pile ${i} from ${p} down to ${p ^ x}`);
      piles[i] = p ^ x;
      break;
    }
  }
  let check = 0;
  for (const p of piles) check ^= p;
  console.log("after the move:", `[${piles.join(", ")}]`, " nim sum:", check);
}
''', java=r'''
import java.util.*;

public class Nim {
    public static void main(String[] args) {
        int[] piles = {3, 4, 5};
        int x = 0;
        for (int p : piles) x ^= p;                  // the nim sum: XOR of all pile sizes
        System.out.println("piles: " + Arrays.toString(piles) + "  nim sum: " + x);
        if (x == 0) System.out.println("nim sum 0: the player to move loses against perfect play");
        else {
            for (int i = 0; i < piles.length; i++) {
                int p = piles[i];
                if ((p ^ x) < p) {                   // this pile can shrink to p ^ x, making the nim sum 0
                    System.out.println("winning move: pile " + i + " from " + p + " down to " + (p ^ x));
                    piles[i] = p ^ x;
                    break;
                }
            }
            int check = 0;
            for (int p : piles) check ^= p;
            System.out.println("after the move: " + Arrays.toString(piles) + "  nim sum: " + check);
        }
    }
}
''', ts=r'''
const piles: number[] = [3, 4, 5];
let x = 0;
for (const p of piles) x ^= p;                // the nim sum: XOR of all pile sizes
console.log("piles:", `[${piles.join(", ")}]`, " nim sum:", x);
if (x === 0) console.log("nim sum 0: the player to move loses against perfect play");
else {
  for (let i = 0; i < piles.length; i++) {
    const p = piles[i];
    if ((p ^ x) < p) {                        // this pile can shrink to p ^ x, making the nim sum 0
      console.log(`winning move: pile ${i} from ${p} down to ${p ^ x}`);
      piles[i] = p ^ x;
      break;
    }
  }
  let check = 0;
  for (const p of piles) check ^= p;
  console.log("after the move:", `[${piles.join(", ")}]`, " nim sum:", check);
}
''')

t.code('grundy', py=r'''
MOVES = [1, 3, 4]                            # you may take 1, 3 or 4 stones from one pile
N = 12
g = [0] * (N + 1)
for i in range(1, N + 1):
    reach = {g[i - m] for m in MOVES if m <= i}
    mex = 0
    while mex in reach:                      # mex: the smallest number not reachable
        mex += 1
    g[i] = mex
print("grundy:", g)

piles = [5, 7, 9]                            # several piles played at once: XOR their grundy values
total = 0
for p in piles:
    total ^= g[p]
print("piles", piles, "-> grundy", [g[p] for p in piles], "-> XOR", total)
print("first player", "wins" if total else "loses")
''', js=r'''
const MOVES = [1, 3, 4];                      // you may take 1, 3 or 4 stones from one pile
const N = 12, g = new Array(N + 1).fill(0);
for (let i = 1; i <= N; i++) {
  const reach = new Set(MOVES.filter(m => m <= i).map(m => g[i - m]));
  let mex = 0;
  while (reach.has(mex)) mex++;               // mex: the smallest number not reachable
  g[i] = mex;
}
console.log("grundy:", `[${g.join(", ")}]`);

const piles = [5, 7, 9];                      // several piles played at once: XOR their grundy values
let total = 0;
for (const p of piles) total ^= g[p];
console.log("piles", `[${piles.join(", ")}]`, "-> grundy", `[${piles.map(p => g[p]).join(", ")}]`, "-> XOR", total);
console.log("first player", total ? "wins" : "loses");
''', java=r'''
import java.util.*;

public class Grundy {
    public static void main(String[] args) {
        int[] MOVES = {1, 3, 4};                     // you may take 1, 3 or 4 stones from one pile
        int N = 12;
        int[] g = new int[N + 1];
        for (int i = 1; i <= N; i++) {
            Set<Integer> reach = new HashSet<>();
            for (int m : MOVES) if (m <= i) reach.add(g[i - m]);
            int mex = 0;
            while (reach.contains(mex)) mex++;       // mex: the smallest number not reachable
            g[i] = mex;
        }
        System.out.println("grundy: " + Arrays.toString(g));
        int[] piles = {5, 7, 9};                     // several piles at once: XOR their grundy values
        int total = 0;
        List<Integer> gs = new ArrayList<>();
        for (int p : piles) { total ^= g[p]; gs.add(g[p]); }
        System.out.println("piles " + Arrays.toString(piles) + " -> grundy " + gs + " -> XOR " + total);
        System.out.println("first player " + (total != 0 ? "wins" : "loses"));
    }
}
''', ts=r'''
const MOVES: number[] = [1, 3, 4];            // you may take 1, 3 or 4 stones from one pile
const N: number = 12, g: number[] = new Array(N + 1).fill(0);
for (let i = 1; i <= N; i++) {
  const reach = new Set<number>(MOVES.filter(m => m <= i).map(m => g[i - m]));
  let mex = 0;
  while (reach.has(mex)) mex++;               // mex: the smallest number not reachable
  g[i] = mex;
}
console.log("grundy:", `[${g.join(", ")}]`);

const piles: number[] = [5, 7, 9];            // several piles played at once: XOR their grundy values
let total = 0;
for (const p of piles) total ^= g[p];
console.log("piles", `[${piles.join(", ")}]`, "-> grundy", `[${piles.map(p => g[p]).join(", ")}]`, "-> XOR", total);
console.log("first player", total ? "wins" : "loses");
''')

t.code('minimax', py=r'''
leaves = [3, 5, 6, 9, 1, 2, 0, -1]           # scores at the end of the game, for the maximiser
visited = 0


def minimax(node, depth, maximising):
    global visited
    if depth == 3:                           # a leaf: the game is over
        visited += 1
        return leaves[node]
    kids = [minimax(2 * node + c, depth + 1, not maximising) for c in (0, 1)]
    return max(kids) if maximising else min(kids)   # I pick my best, you pick my worst


print("best score with perfect play:", minimax(0, 0, True))
print("leaves looked at:", visited)
''', js=r'''
const leaves = [3, 5, 6, 9, 1, 2, 0, -1];     // scores at the end of the game, for the maximiser
let visited = 0;

function minimax(node, depth, maximising) {
  if (depth === 3) { visited++; return leaves[node]; }   // a leaf: the game is over
  const kids = [0, 1].map(c => minimax(2 * node + c, depth + 1, !maximising));
  return maximising ? Math.max(...kids) : Math.min(...kids);   // I pick my best, you pick my worst
}

console.log("best score with perfect play:", minimax(0, 0, true));
console.log("leaves looked at:", visited);
''', java=r'''
public class Minimax {
    static int[] leaves = {3, 5, 6, 9, 1, 2, 0, -1};   // scores at the end of the game, for the maximiser
    static int visited = 0;

    static int minimax(int node, int depth, boolean maximising) {
        if (depth == 3) { visited++; return leaves[node]; }   // a leaf: the game is over
        int a = minimax(2 * node, depth + 1, !maximising), b = minimax(2 * node + 1, depth + 1, !maximising);
        return maximising ? Math.max(a, b) : Math.min(a, b);  // I pick my best, you pick my worst
    }

    public static void main(String[] args) {
        System.out.println("best score with perfect play: " + minimax(0, 0, true));
        System.out.println("leaves looked at: " + visited);
    }
}
''', ts=r'''
const leaves: number[] = [3, 5, 6, 9, 1, 2, 0, -1];   // scores at the end of the game, for the maximiser
let visited = 0;

function minimax(node: number, depth: number, maximising: boolean): number {
  if (depth === 3) { visited++; return leaves[node]; }   // a leaf: the game is over
  const kids = [0, 1].map(c => minimax(2 * node + c, depth + 1, !maximising));
  return maximising ? Math.max(...kids) : Math.min(...kids);   // I pick my best, you pick my worst
}

console.log("best score with perfect play:", minimax(0, 0, true));
console.log("leaves looked at:", visited);
''')

t.code('alphabeta', py=r'''
leaves = [3, 5, 6, 9, 1, 2, 0, -1]
visited = []


def search(node, depth, alpha, beta, maximising):
    # alpha: the best the maximiser is already sure of, beta: the best the minimiser is sure of
    if depth == 3:
        visited.append(leaves[node])
        return leaves[node]
    best = float('-inf') if maximising else float('inf')
    for c in (0, 1):
        v = search(2 * node + c, depth + 1, alpha, beta, not maximising)
        if maximising:
            best = max(best, v)
            alpha = max(alpha, best)
        else:
            best = min(best, v)
            beta = min(beta, best)
        if alpha >= beta:
            print(f"prune at depth {depth}: alpha {alpha} >= beta {beta}")
            break                            # the other player will never let the game come here
    return best


print("best score:", search(0, 0, float('-inf'), float('inf'), True))
print("leaves looked at:", visited, f"({len(visited)} of 8)")
''', js=r'''
const leaves = [3, 5, 6, 9, 1, 2, 0, -1];
const visited = [];

function search(node, depth, alpha, beta, maximising) {
  // alpha: the best the maximiser is already sure of, beta: the best the minimiser is sure of
  if (depth === 3) { visited.push(leaves[node]); return leaves[node]; }
  let best = maximising ? -Infinity : Infinity;
  for (const c of [0, 1]) {
    const v = search(2 * node + c, depth + 1, alpha, beta, !maximising);
    if (maximising) { best = Math.max(best, v); alpha = Math.max(alpha, best); }
    else { best = Math.min(best, v); beta = Math.min(beta, best); }
    if (alpha >= beta) {
      console.log(`prune at depth ${depth}: alpha ${alpha} >= beta ${beta}`);
      break;                                  // the other player will never let the game come here
    }
  }
  return best;
}

console.log("best score:", search(0, 0, -Infinity, Infinity, true));
console.log("leaves looked at:", `[${visited.join(", ")}]`, `(${visited.length} of 8)`);
''', java=r'''
import java.util.*;

public class AlphaBeta {
    static int[] leaves = {3, 5, 6, 9, 1, 2, 0, -1};
    static List<Integer> visited = new ArrayList<>();
    static final int INF = Integer.MAX_VALUE;

    static int search(int node, int depth, int alpha, int beta, boolean maximising) {
        // alpha: the best the maximiser is already sure of, beta: the best the minimiser is sure of
        if (depth == 3) { visited.add(leaves[node]); return leaves[node]; }
        int best = maximising ? -INF : INF;
        for (int c = 0; c < 2; c++) {
            int v = search(2 * node + c, depth + 1, alpha, beta, !maximising);
            if (maximising) { best = Math.max(best, v); alpha = Math.max(alpha, best); }
            else { best = Math.min(best, v); beta = Math.min(beta, best); }
            if (alpha >= beta) {
                System.out.println("prune at depth " + depth + ": alpha " + alpha + " >= beta " + beta);
                break;                               // the other player will never let the game come here
            }
        }
        return best;
    }

    public static void main(String[] args) {
        System.out.println("best score: " + search(0, 0, -INF, INF, true));
        System.out.println("leaves looked at: " + visited + " (" + visited.size() + " of 8)");
    }
}
''', ts=r'''
const leaves: number[] = [3, 5, 6, 9, 1, 2, 0, -1];
const visited: number[] = [];

function search(node: number, depth: number, alpha: number, beta: number, maximising: boolean): number {
  // alpha: the best the maximiser is already sure of, beta: the best the minimiser is sure of
  if (depth === 3) { visited.push(leaves[node]); return leaves[node]; }
  let best = maximising ? -Infinity : Infinity;
  for (const c of [0, 1]) {
    const v = search(2 * node + c, depth + 1, alpha, beta, !maximising);
    if (maximising) { best = Math.max(best, v); alpha = Math.max(alpha, best); }
    else { best = Math.min(best, v); beta = Math.min(beta, best); }
    if (alpha >= beta) {
      console.log(`prune at depth ${depth}: alpha ${alpha} >= beta ${beta}`);
      break;                                  // the other player will never let the game come here
    }
  }
  return best;
}

console.log("best score:", search(0, 0, -Infinity, Infinity, true));
console.log("leaves looked at:", `[${visited.join(", ")}]`, `(${visited.length} of 8)`);
''')

t.code('ends', py=r'''
coins = [8, 15, 3, 7]                        # players take turns taking a coin from either end
n = len(coins)
lead = [[0] * n for _ in range(n)]           # lead[i][j]: how far the player to move can get ahead on coins[i..j]
for i in range(n):
    lead[i][i] = coins[i]
for length in range(2, n + 1):
    for i in range(n - length + 1):
        j = i + length - 1
        # take one end, then the other player leads by their best on what is left
        lead[i][j] = max(coins[i] - lead[i + 1][j], coins[j] - lead[i][j - 1])
for row in lead:
    print(row)
total = sum(coins)
first = (total + lead[0][n - 1]) // 2
print(f"first player gets {first}, second gets {total - first}")
''', js=r'''
const coins = [8, 15, 3, 7];                  // players take turns taking a coin from either end
const n = coins.length;
const lead = Array.from({ length: n }, () => new Array(n).fill(0));   // lead[i][j] on coins[i..j]
for (let i = 0; i < n; i++) lead[i][i] = coins[i];
for (let len = 2; len <= n; len++)
  for (let i = 0; i + len - 1 < n; i++) {
    const j = i + len - 1;
    // take one end, then the other player leads by their best on what is left
    lead[i][j] = Math.max(coins[i] - lead[i + 1][j], coins[j] - lead[i][j - 1]);
  }
for (const row of lead) console.log(`[${row.join(", ")}]`);
const total = coins.reduce((a, b) => a + b, 0), first = (total + lead[0][n - 1]) / 2;
console.log(`first player gets ${first}, second gets ${total - first}`);
''', java=r'''
import java.util.*;

public class CoinsFromEnds {
    public static void main(String[] args) {
        int[] coins = {8, 15, 3, 7};                 // players take turns taking a coin from either end
        int n = coins.length;
        int[][] lead = new int[n][n];                // lead[i][j]: how far ahead the mover gets on coins[i..j]
        for (int i = 0; i < n; i++) lead[i][i] = coins[i];
        for (int len = 2; len <= n; len++)
            for (int i = 0; i + len - 1 < n; i++) {
                int j = i + len - 1;
                // take one end, then the other player leads by their best on what is left
                lead[i][j] = Math.max(coins[i] - lead[i + 1][j], coins[j] - lead[i][j - 1]);
            }
        for (int[] row : lead) System.out.println(Arrays.toString(row));
        int total = Arrays.stream(coins).sum(), first = (total + lead[0][n - 1]) / 2;
        System.out.println("first player gets " + first + ", second gets " + (total - first));
    }
}
''', ts=r'''
const coins: number[] = [8, 15, 3, 7];        // players take turns taking a coin from either end
const n = coins.length;
const lead: number[][] = Array.from({ length: n }, () => new Array(n).fill(0));   // lead on coins[i..j]
for (let i = 0; i < n; i++) lead[i][i] = coins[i];
for (let len = 2; len <= n; len++)
  for (let i = 0; i + len - 1 < n; i++) {
    const j = i + len - 1;
    // take one end, then the other player leads by their best on what is left
    lead[i][j] = Math.max(coins[i] - lead[i + 1][j], coins[j] - lead[i][j - 1]);
  }
for (const row of lead) console.log(`[${row.join(", ")}]`);
const total = coins.reduce((a, b) => a + b, 0), first = (total + lead[0][n - 1]) / 2;
console.log(`first player gets ${first}, second gets ${total - first}`);
''')

# ---------------------------------------------------------------- practice programs
t.code('p_nim', py=r'''
def can_win_nim(n):
    return n % 4 != 0                        # multiples of 4 are the losing positions


for n in [4, 1, 2, 7, 8]:
    print(n, str(can_win_nim(n)).lower())
''', js=r'''
function canWinNim(n) {
  return n % 4 !== 0;                         // multiples of 4 are the losing positions
}

for (const n of [4, 1, 2, 7, 8]) console.log(n, canWinNim(n));
''', java=r'''
public class NimGame {
    static boolean canWinNim(int n) {
        return n % 4 != 0;                           // multiples of 4 are the losing positions
    }

    public static void main(String[] args) {
        for (int n : new int[]{4, 1, 2, 7, 8}) System.out.println(n + " " + canWinNim(n));
    }
}
''', ts=r'''
function canWinNim(n: number): boolean {
  return n % 4 !== 0;                         // multiples of 4 are the losing positions
}

for (const n of [4, 1, 2, 7, 8]) console.log(n, canWinNim(n));
''')

t.code('p_divisor', py=r'''
def divisor_game(n):
    win = [False] * (n + 1)
    for i in range(2, n + 1):
        # move: pick x with 0 < x < i and i % x == 0, leaving i - x
        win[i] = any(i % x == 0 and not win[i - x] for x in range(1, i))
    return win[n]


for n in [2, 3, 4, 5]:
    print(n, str(divisor_game(n)).lower())
''', js=r'''
function divisorGame(n) {
  const win = new Array(n + 1).fill(false);
  for (let i = 2; i <= n; i++)
    for (let x = 1; x < i; x++)
      if (i % x === 0 && !win[i - x]) { win[i] = true; break; }   // a move that leaves a losing position
  return win[n];
}

for (const n of [2, 3, 4, 5]) console.log(n, divisorGame(n));
''', java=r'''
public class DivisorGame {
    static boolean divisorGame(int n) {
        boolean[] win = new boolean[n + 1];
        for (int i = 2; i <= n; i++)
            for (int x = 1; x < i; x++)
                if (i % x == 0 && !win[i - x]) { win[i] = true; break; }   // leaves a losing position
        return win[n];
    }

    public static void main(String[] args) {
        for (int n : new int[]{2, 3, 4, 5}) System.out.println(n + " " + divisorGame(n));
    }
}
''', ts=r'''
function divisorGame(n: number): boolean {
  const win: boolean[] = new Array(n + 1).fill(false);
  for (let i = 2; i <= n; i++)
    for (let x = 1; x < i; x++)
      if (i % x === 0 && !win[i - x]) { win[i] = true; break; }   // a move that leaves a losing position
  return win[n];
}

for (const n of [2, 3, 4, 5]) console.log(n, divisorGame(n));
''')

t.code('p_stone', py=r'''
def stone_game(piles):
    n = len(piles)
    lead = [[0] * n for _ in range(n)]       # best lead for the player to move on piles[i..j]
    for i in range(n - 1, -1, -1):
        lead[i][i] = piles[i]
        for j in range(i + 1, n):
            lead[i][j] = max(piles[i] - lead[i + 1][j], piles[j] - lead[i][j - 1])
    return lead[0][n - 1] > 0


print(str(stone_game([5, 3, 4, 5])).lower())
print(str(stone_game([3, 7, 2, 3])).lower())
''', js=r'''
function stoneGame(piles) {
  const n = piles.length, lead = Array.from({ length: n }, () => new Array(n).fill(0));   // best lead on piles[i..j]
  for (let i = n - 1; i >= 0; i--) {
    lead[i][i] = piles[i];
    for (let j = i + 1; j < n; j++) lead[i][j] = Math.max(piles[i] - lead[i + 1][j], piles[j] - lead[i][j - 1]);
  }
  return lead[0][n - 1] > 0;
}

console.log(stoneGame([5, 3, 4, 5]));
console.log(stoneGame([3, 7, 2, 3]));
''', java=r'''
public class StoneGame {
    static boolean stoneGame(int[] piles) {
        int n = piles.length;
        int[][] lead = new int[n][n];                // best lead for the player to move on piles[i..j]
        for (int i = n - 1; i >= 0; i--) {
            lead[i][i] = piles[i];
            for (int j = i + 1; j < n; j++) lead[i][j] = Math.max(piles[i] - lead[i + 1][j], piles[j] - lead[i][j - 1]);
        }
        return lead[0][n - 1] > 0;
    }

    public static void main(String[] args) {
        System.out.println(stoneGame(new int[]{5, 3, 4, 5}));
        System.out.println(stoneGame(new int[]{3, 7, 2, 3}));
    }
}
''', ts=r'''
function stoneGame(piles: number[]): boolean {
  const n = piles.length, lead: number[][] = Array.from({ length: n }, () => new Array(n).fill(0));
  for (let i = n - 1; i >= 0; i--) {         // best lead for the player to move on piles[i..j]
    lead[i][i] = piles[i];
    for (let j = i + 1; j < n; j++) lead[i][j] = Math.max(piles[i] - lead[i + 1][j], piles[j] - lead[i][j - 1]);
  }
  return lead[0][n - 1] > 0;
}

console.log(stoneGame([5, 3, 4, 5]));
console.log(stoneGame([3, 7, 2, 3]));
''')

t.code('p_squares', py=r'''
def winner_square_game(n):
    win = [False] * (n + 1)
    for i in range(1, n + 1):
        k = 1
        while k * k <= i:
            if not win[i - k * k]:           # taking k*k stones leaves a losing position
                win[i] = True
                break
            k += 1
    return win[n]


for n in [1, 2, 4, 7, 17]:
    print(n, str(winner_square_game(n)).lower())
''', js=r'''
function winnerSquareGame(n) {
  const win = new Array(n + 1).fill(false);
  for (let i = 1; i <= n; i++)
    for (let k = 1; k * k <= i; k++)
      if (!win[i - k * k]) { win[i] = true; break; }   // taking k*k stones leaves a losing position
  return win[n];
}

for (const n of [1, 2, 4, 7, 17]) console.log(n, winnerSquareGame(n));
''', java=r'''
public class StoneGameIV {
    static boolean winnerSquareGame(int n) {
        boolean[] win = new boolean[n + 1];
        for (int i = 1; i <= n; i++)
            for (int k = 1; k * k <= i; k++)
                if (!win[i - k * k]) { win[i] = true; break; }   // leaves a losing position
        return win[n];
    }

    public static void main(String[] args) {
        for (int n : new int[]{1, 2, 4, 7, 17}) System.out.println(n + " " + winnerSquareGame(n));
    }
}
''', ts=r'''
function winnerSquareGame(n: number): boolean {
  const win: boolean[] = new Array(n + 1).fill(false);
  for (let i = 1; i <= n; i++)
    for (let k = 1; k * k <= i; k++)
      if (!win[i - k * k]) { win[i] = true; break; }   // taking k*k stones leaves a losing position
  return win[n];
}

for (const n of [1, 2, 4, 7, 17]) console.log(n, winnerSquareGame(n));
''')

t.code('p_canwin', py=r'''
from functools import lru_cache


def can_i_win(max_choosable, desired_total):
    if max_choosable * (max_choosable + 1) // 2 < desired_total:
        return False                         # even all numbers together cannot reach the total
    if desired_total <= 0:
        return True

    @lru_cache(maxsize=None)
    def win(used, left):                     # used: bitmask of numbers already taken
        for x in range(1, max_choosable + 1):
            bit = 1 << x
            if used & bit:
                continue
            if x >= left or not win(used | bit, left - x):
                return True                  # reach the total now, or leave a losing position
        return False

    return win(0, desired_total)


print(str(can_i_win(10, 11)).lower(), str(can_i_win(10, 0)).lower(), str(can_i_win(10, 1)).lower(), str(can_i_win(4, 6)).lower())
''', js=r'''
function canIWin(maxChoosable, desiredTotal) {
  if ((maxChoosable * (maxChoosable + 1)) / 2 < desiredTotal) return false;   // all numbers are not enough
  if (desiredTotal <= 0) return true;
  const memo = new Map();
  const win = (used, left) => {               // used: bitmask of numbers already taken
    if (memo.has(used)) return memo.get(used);
    let res = false;
    for (let x = 1; x <= maxChoosable && !res; x++) {
      const bit = 1 << x;
      if (used & bit) continue;
      if (x >= left || !win(used | bit, left - x)) res = true;   // reach it now, or leave a losing spot
    }
    memo.set(used, res);
    return res;
  };
  return win(0, desiredTotal);
}

console.log(canIWin(10, 11), canIWin(10, 0), canIWin(10, 1), canIWin(4, 6));
''', java=r'''
import java.util.*;

public class CanIWin {
    static int maxC;
    static Map<Integer, Boolean> memo;

    static boolean win(int used, int left) {         // used: bitmask of numbers already taken
        if (memo.containsKey(used)) return memo.get(used);
        boolean res = false;
        for (int x = 1; x <= maxC && !res; x++) {
            int bit = 1 << x;
            if ((used & bit) != 0) continue;
            if (x >= left || !win(used | bit, left - x)) res = true;   // reach it now, or leave a losing spot
        }
        memo.put(used, res);
        return res;
    }

    static boolean canIWin(int maxChoosable, int desiredTotal) {
        if (maxChoosable * (maxChoosable + 1) / 2 < desiredTotal) return false;   // all numbers are not enough
        if (desiredTotal <= 0) return true;
        maxC = maxChoosable; memo = new HashMap<>();
        return win(0, desiredTotal);
    }

    public static void main(String[] args) {
        System.out.println(canIWin(10, 11) + " " + canIWin(10, 0) + " " + canIWin(10, 1) + " " + canIWin(4, 6));
    }
}
''', ts=r'''
function canIWin(maxChoosable: number, desiredTotal: number): boolean {
  if ((maxChoosable * (maxChoosable + 1)) / 2 < desiredTotal) return false;   // all numbers are not enough
  if (desiredTotal <= 0) return true;
  const memo = new Map<number, boolean>();
  const win = (used: number, left: number): boolean => {   // used: bitmask of numbers already taken
    if (memo.has(used)) return memo.get(used)!;
    let res = false;
    for (let x = 1; x <= maxChoosable && !res; x++) {
      const bit = 1 << x;
      if (used & bit) continue;
      if (x >= left || !win(used | bit, left - x)) res = true;   // reach it now, or leave a losing spot
    }
    memo.set(used, res);
    return res;
  };
  return win(0, desiredTotal);
}

console.log(canIWin(10, 11), canIWin(10, 0), canIWin(10, 1), canIWin(4, 6));
''')

t.code('p_stone3', py=r'''
def stone_game_iii(values):
    n = len(values)
    lead = [0] * (n + 3)                     # lead[i]: best lead for the player to move from stone i
    for i in range(n - 1, -1, -1):
        best, took = float('-inf'), 0
        for k in range(3):                   # take 1, 2 or 3 stones from the front
            if i + k < n:
                took += values[i + k]
                best = max(best, took - lead[i + k + 1])
        lead[i] = best
    return "Alice" if lead[0] > 0 else "Bob" if lead[0] < 0 else "Tie"


for v in [[1, 2, 3, 7], [1, 2, 3, -9], [1, 2, 3, 6]]:
    print(stone_game_iii(v))
''', js=r'''
function stoneGameIII(values) {
  const n = values.length, lead = new Array(n + 3).fill(0);   // lead[i]: best lead for the mover from i
  for (let i = n - 1; i >= 0; i--) {
    let best = -Infinity, took = 0;
    for (let k = 0; k < 3 && i + k < n; k++) {  // take 1, 2 or 3 stones from the front
      took += values[i + k];
      best = Math.max(best, took - lead[i + k + 1]);
    }
    lead[i] = best;
  }
  return lead[0] > 0 ? "Alice" : lead[0] < 0 ? "Bob" : "Tie";
}

for (const v of [[1, 2, 3, 7], [1, 2, 3, -9], [1, 2, 3, 6]]) console.log(stoneGameIII(v));
''', java=r'''
public class StoneGameIII {
    static String stoneGameIII(int[] values) {
        int n = values.length;
        int[] lead = new int[n + 3];                 // lead[i]: best lead for the player to move from stone i
        for (int i = n - 1; i >= 0; i--) {
            int best = Integer.MIN_VALUE, took = 0;
            for (int k = 0; k < 3 && i + k < n; k++) {   // take 1, 2 or 3 stones from the front
                took += values[i + k];
                best = Math.max(best, took - lead[i + k + 1]);
            }
            lead[i] = best;
        }
        return lead[0] > 0 ? "Alice" : lead[0] < 0 ? "Bob" : "Tie";
    }

    public static void main(String[] args) {
        for (int[] v : new int[][]{{1, 2, 3, 7}, {1, 2, 3, -9}, {1, 2, 3, 6}}) System.out.println(stoneGameIII(v));
    }
}
''', ts=r'''
function stoneGameIII(values: number[]): string {
  const n = values.length, lead: number[] = new Array(n + 3).fill(0);   // best lead for the mover from i
  for (let i = n - 1; i >= 0; i--) {
    let best = -Infinity, took = 0;
    for (let k = 0; k < 3 && i + k < n; k++) {  // take 1, 2 or 3 stones from the front
      took += values[i + k];
      best = Math.max(best, took - lead[i + k + 1]);
    }
    lead[i] = best;
  }
  return lead[0] > 0 ? "Alice" : lead[0] < 0 ? "Bob" : "Tie";
}

for (const v of [[1, 2, 3, 7], [1, 2, 3, -9], [1, 2, 3, 6]]) console.log(stoneGameIII(v));
''')

t.code('p_stone5', py=r'''
def stone_game_v(stones):
    n = len(stones)
    pre = [0]
    for s in stones:
        pre.append(pre[-1] + s)
    best = [[0] * n for _ in range(n)]       # best[i][j]: Alice's score on stones[i..j]
    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            for cut in range(i, j):          # split into [i..cut] and [cut+1..j]
                left, right = pre[cut + 1] - pre[i], pre[j + 1] - pre[cut + 1]
                if left < right:             # Bob throws away the bigger row
                    score = left + best[i][cut]
                elif left > right:
                    score = right + best[cut + 1][j]
                else:                        # equal rows: Alice picks which to keep
                    score = left + max(best[i][cut], best[cut + 1][j])
                best[i][j] = max(best[i][j], score)
    return best[0][n - 1]


print(stone_game_v([6, 2, 3, 4, 5, 5]), stone_game_v([7, 7, 7, 7, 7, 7, 7]), stone_game_v([4]))
''', js=r'''
function stoneGameV(stones) {
  const n = stones.length, pre = [0];
  for (const s of stones) pre.push(pre[pre.length - 1] + s);
  const best = Array.from({ length: n }, () => new Array(n).fill(0));   // Alice's score on stones[i..j]
  for (let len = 2; len <= n; len++)
    for (let i = 0; i + len - 1 < n; i++) {
      const j = i + len - 1;
      for (let cut = i; cut < j; cut++) {     // split into [i..cut] and [cut+1..j]
        const left = pre[cut + 1] - pre[i], right = pre[j + 1] - pre[cut + 1];
        let score;
        if (left < right) score = left + best[i][cut];            // Bob throws away the bigger row
        else if (left > right) score = right + best[cut + 1][j];
        else score = left + Math.max(best[i][cut], best[cut + 1][j]);   // equal: Alice picks
        best[i][j] = Math.max(best[i][j], score);
      }
    }
  return best[0][n - 1];
}

console.log(stoneGameV([6, 2, 3, 4, 5, 5]), stoneGameV([7, 7, 7, 7, 7, 7, 7]), stoneGameV([4]));
''', java=r'''
public class StoneGameV {
    static int stoneGameV(int[] stones) {
        int n = stones.length;
        int[] pre = new int[n + 1];
        for (int i = 0; i < n; i++) pre[i + 1] = pre[i] + stones[i];
        int[][] best = new int[n][n];                // best[i][j]: Alice's score on stones[i..j]
        for (int len = 2; len <= n; len++)
            for (int i = 0; i + len - 1 < n; i++) {
                int j = i + len - 1;
                for (int cut = i; cut < j; cut++) {  // split into [i..cut] and [cut+1..j]
                    int left = pre[cut + 1] - pre[i], right = pre[j + 1] - pre[cut + 1], score;
                    if (left < right) score = left + best[i][cut];            // Bob throws away the bigger row
                    else if (left > right) score = right + best[cut + 1][j];
                    else score = left + Math.max(best[i][cut], best[cut + 1][j]);   // equal: Alice picks
                    best[i][j] = Math.max(best[i][j], score);
                }
            }
        return best[0][n - 1];
    }

    public static void main(String[] args) {
        System.out.println(stoneGameV(new int[]{6, 2, 3, 4, 5, 5}) + " " + stoneGameV(new int[]{7, 7, 7, 7, 7, 7, 7}) + " " + stoneGameV(new int[]{4}));
    }
}
''', ts=r'''
function stoneGameV(stones: number[]): number {
  const n = stones.length, pre: number[] = [0];
  for (const s of stones) pre.push(pre[pre.length - 1] + s);
  const best: number[][] = Array.from({ length: n }, () => new Array(n).fill(0));   // Alice's score
  for (let len = 2; len <= n; len++)
    for (let i = 0; i + len - 1 < n; i++) {
      const j = i + len - 1;
      for (let cut = i; cut < j; cut++) {     // split into [i..cut] and [cut+1..j]
        const left = pre[cut + 1] - pre[i], right = pre[j + 1] - pre[cut + 1];
        let score: number;
        if (left < right) score = left + best[i][cut];            // Bob throws away the bigger row
        else if (left > right) score = right + best[cut + 1][j];
        else score = left + Math.max(best[i][cut], best[cut + 1][j]);   // equal: Alice picks
        best[i][j] = Math.max(best[i][j], score);
      }
    }
  return best[0][n - 1];
}

console.log(stoneGameV([6, 2, 3, 4, 5, 5]), stoneGameV([7, 7, 7, 7, 7, 7, 7]), stoneGameV([4]));
''')

t.code('p_catmouse', py=r'''
from collections import deque


def cat_mouse_game(graph):
    n = len(graph)
    MOUSE, CAT = 0, 1                        # whose turn it is
    result = [[[0] * 2 for _ in range(n)] for _ in range(n)]   # 0 draw, 1 mouse wins, 2 cat wins
    degree = [[[0] * 2 for _ in range(n)] for _ in range(n)]
    for m in range(n):
        for c in range(n):
            degree[m][c][MOUSE] = len(graph[m])
            degree[m][c][CAT] = len(graph[c]) - (0 in graph[c])   # the cat may not enter the hole
    q = deque()
    for c in range(1, n):
        for t in (MOUSE, CAT):
            result[0][c][t] = 1                      # mouse in the hole: mouse wins
            q.append((0, c, t))
            result[c][c][t] = 2                      # cat on the mouse: cat wins
            q.append((c, c, t))
    while q:                                         # work backwards from the known endings
        m, c, t = q.popleft()
        r = result[m][c][t]
        if t == MOUSE:                               # the cat moved last to reach this state
            prev = [(m, pc, CAT) for pc in graph[c] if pc != 0]
        else:
            prev = [(pm, c, MOUSE) for pm in graph[m]]
        for pm, pc, pt in prev:
            if result[pm][pc][pt]:
                continue
            if (r == 1 and pt == MOUSE) or (r == 2 and pt == CAT):
                result[pm][pc][pt] = r               # the mover can choose this winning move
                q.append((pm, pc, pt))
            else:
                degree[pm][pc][pt] -= 1
                if degree[pm][pc][pt] == 0:          # every move leads to a loss for the mover
                    result[pm][pc][pt] = r
                    q.append((pm, pc, pt))
    return result[1][2][MOUSE]


print(cat_mouse_game([[2, 5], [3], [0, 4, 5], [1, 4, 5], [2, 3], [0, 2, 3]]))
print(cat_mouse_game([[1, 3], [0], [3], [0, 2]]))
''', js=r'''
function catMouseGame(graph) {
  const n = graph.length, MOUSE = 0, CAT = 1;   // whose turn it is
  const mk = f => Array.from({ length: n }, (_, m) => Array.from({ length: n }, (_, c) => [f(m, c, 0), f(m, c, 1)]));
  const result = mk(() => 0);                 // 0 draw, 1 mouse wins, 2 cat wins
  const degree = mk((m, c, t) => (t === MOUSE ? graph[m].length : graph[c].length - (graph[c].includes(0) ? 1 : 0)));
  const q = [];
  for (let c = 1; c < n; c++)
    for (const t of [MOUSE, CAT]) {
      result[0][c][t] = 1; q.push([0, c, t]);   // mouse in the hole: mouse wins
      result[c][c][t] = 2; q.push([c, c, t]);   // cat on the mouse: cat wins
    }
  for (let i = 0; i < q.length; i++) {        // work backwards from the known endings
    const [m, c, t] = q[i], r = result[m][c][t];
    const prev = t === MOUSE ? graph[c].filter(pc => pc !== 0).map(pc => [m, pc, CAT]) : graph[m].map(pm => [pm, c, MOUSE]);
    for (const [pm, pc, pt] of prev) {
      if (result[pm][pc][pt]) continue;
      if ((r === 1 && pt === MOUSE) || (r === 2 && pt === CAT)) { result[pm][pc][pt] = r; q.push([pm, pc, pt]); }
      else if (--degree[pm][pc][pt] === 0) { result[pm][pc][pt] = r; q.push([pm, pc, pt]); }   // every move loses
    }
  }
  return result[1][2][MOUSE];
}

console.log(catMouseGame([[2, 5], [3], [0, 4, 5], [1, 4, 5], [2, 3], [0, 2, 3]]));
console.log(catMouseGame([[1, 3], [0], [3], [0, 2]]));
''', java=r'''
import java.util.*;

public class CatAndMouse {
    static int catMouseGame(int[][] graph) {
        int n = graph.length, MOUSE = 0, CAT = 1;    // whose turn it is
        int[][][] result = new int[n][n][2], degree = new int[n][n][2];   // 0 draw, 1 mouse wins, 2 cat wins
        for (int m = 0; m < n; m++)
            for (int c = 0; c < n; c++) {
                degree[m][c][MOUSE] = graph[m].length;
                int d = graph[c].length;
                for (int x : graph[c]) if (x == 0) d--;   // the cat may not enter the hole
                degree[m][c][CAT] = d;
            }
        ArrayDeque<int[]> q = new ArrayDeque<>();
        for (int c = 1; c < n; c++)
            for (int t = 0; t < 2; t++) {
                result[0][c][t] = 1; q.add(new int[]{0, c, t});   // mouse in the hole: mouse wins
                result[c][c][t] = 2; q.add(new int[]{c, c, t});   // cat on the mouse: cat wins
            }
        while (!q.isEmpty()) {                       // work backwards from the known endings
            int[] s = q.poll();
            int m = s[0], c = s[1], t = s[2], r = result[m][c][t];
            List<int[]> prev = new ArrayList<>();
            if (t == MOUSE) { for (int pc : graph[c]) if (pc != 0) prev.add(new int[]{m, pc, CAT}); }
            else for (int pm : graph[m]) prev.add(new int[]{pm, c, MOUSE});
            for (int[] p : prev) {
                if (result[p[0]][p[1]][p[2]] != 0) continue;
                if ((r == 1 && p[2] == MOUSE) || (r == 2 && p[2] == CAT)) { result[p[0]][p[1]][p[2]] = r; q.add(p); }
                else if (--degree[p[0]][p[1]][p[2]] == 0) { result[p[0]][p[1]][p[2]] = r; q.add(p); }   // every move loses
            }
        }
        return result[1][2][MOUSE];
    }

    public static void main(String[] args) {
        System.out.println(catMouseGame(new int[][]{{2, 5}, {3}, {0, 4, 5}, {1, 4, 5}, {2, 3}, {0, 2, 3}}));
        System.out.println(catMouseGame(new int[][]{{1, 3}, {0}, {3}, {0, 2}}));
    }
}
''', ts=r'''
function catMouseGame(graph: number[][]): number {
  const n = graph.length, MOUSE = 0, CAT = 1;   // whose turn it is
  const mk = (f: (m: number, c: number, t: number) => number): number[][][] =>
    Array.from({ length: n }, (_, m) => Array.from({ length: n }, (_, c) => [f(m, c, 0), f(m, c, 1)]));
  const result = mk(() => 0);                 // 0 draw, 1 mouse wins, 2 cat wins
  const degree = mk((m, c, t) => (t === MOUSE ? graph[m].length : graph[c].length - (graph[c].includes(0) ? 1 : 0)));
  const q: number[][] = [];
  for (let c = 1; c < n; c++)
    for (const t of [MOUSE, CAT]) {
      result[0][c][t] = 1; q.push([0, c, t]);   // mouse in the hole: mouse wins
      result[c][c][t] = 2; q.push([c, c, t]);   // cat on the mouse: cat wins
    }
  for (let i = 0; i < q.length; i++) {        // work backwards from the known endings
    const [m, c, t] = q[i], r = result[m][c][t];
    const prev = t === MOUSE ? graph[c].filter(pc => pc !== 0).map(pc => [m, pc, CAT]) : graph[m].map(pm => [pm, c, MOUSE]);
    for (const [pm, pc, pt] of prev) {
      if (result[pm][pc][pt]) continue;
      if ((r === 1 && pt === MOUSE) || (r === 2 && pt === CAT)) { result[pm][pc][pt] = r; q.push([pm, pc, pt]); }
      else if (--degree[pm][pc][pt] === 0) { result[pm][pc][pt] = r; q.push([pm, pc, pt]); }   // every move loses
    }
  }
  return result[1][2][MOUSE];
}

console.log(catMouseGame([[2, 5], [3], [0, 4, 5], [1, 4, 5], [2, 3], [0, 2, 3]]));
console.log(catMouseGame([[1, 3], [0], [3], [0, 2]]));
''')

# ---------------------------------------------------------------- practice
t.leet(292, 'e', 'p_nim', title='Nim Game', url='https://leetcode.com/problems/nim-game/', diff='Easy',
       statement='<p>There are n stones. You and a friend take turns removing 1 to 3 stones, and you go first. Whoever takes the last stone wins. Return true if you can win with perfect play.</p>',
       example='n = 4  →  false\nn = 1  →  true\nn = 2  →  true',
       hint='Fill a win and lose table for small n and look for a pattern.',
       approach='<p>The losing positions are 0, 4, 8, 12 and so on. From a multiple of 4, any move leaves a non multiple, and from a non multiple you can always move to a multiple of 4. So you win exactly when n % 4 != 0.</p>',
       time='O(1)', space='O(1)')
t.leet(1025, 'e', 'p_divisor', title='Divisor Game', url='https://leetcode.com/problems/divisor-game/', diff='Easy',
       statement='<p>Starting with n, a player picks x with 0 &lt; x &lt; n and n % x == 0, and replaces n with n − x. A player who cannot move loses. Alice goes first. Return true if Alice wins with perfect play.</p>',
       example='n = 2  →  true\nn = 3  →  false',
       hint='Mark each number as winning or losing from the bottom up.',
       approach='<p>win[i] is true if some legal x leaves a losing position i − x. The table shows that even numbers win and odd numbers lose, which a short proof confirms: from an odd number every divisor is odd, so you always hand back an even number.</p>',
       time='O(n²)', space='O(n)')
t.leet(877, 'm', 'p_stone', title='Stone Game', url='https://leetcode.com/problems/stone-game/', diff='Medium',
       statement='<p>An even number of piles sit in a row. Alice and Bob take turns taking a whole pile from either end, Alice first. The total is odd, so there are no ties. Return true if Alice wins.</p>',
       example='piles = [5,3,4,5]  →  true\npiles = [3,7,2,3]  →  true',
       hint='Track the lead of the player to move, not their total.',
       approach='<p>lead[i][j] = max(piles[i] − lead[i+1][j], piles[j] − lead[i][j−1]). Taking a pile gains it, then the opponent gets their best lead on the rest. Alice wins if lead[0][n−1] &gt; 0. With an even count Alice can also always take all odd or all even positions, so the answer is always true.</p>',
       time='O(n²)', space='O(n²)')
t.leet(1510, 'm', 'p_squares', title='Stone Game IV', url='https://leetcode.com/problems/stone-game-iv/', diff='Hard',
       statement='<p>There are n stones. On each turn a player removes a non zero square number of stones (1, 4, 9 …). A player who cannot move loses. Alice starts. Return true if Alice wins.</p>',
       example='n = 1  →  true\nn = 2  →  false\nn = 4  →  true\nn = 7  →  false\nn = 17  →  false',
       hint='The same win and lose table as the lesson, with square moves.',
       approach='<p>win[i] is true when some k with k² ≤ i leaves a losing position i − k². Fill it from 1 up to n. There are about √n moves from each position.</p>',
       time='O(n √n)', space='O(n)')
t.leet(464, 'h', 'p_canwin', title='Can I Win', url='https://leetcode.com/problems/can-i-win/', diff='Medium',
       statement='<p>Two players take turns picking numbers from 1 to maxChoosableInteger without reuse and add them to a running total. The first to reach desiredTotal or more wins. Return true if the first player can force a win.</p>',
       example='max = 10, total = 11  →  false\nmax = 10, total = 0  →  true\nmax = 10, total = 1  →  true',
       hint='The numbers already used decide everything. Store them as a bitmask.',
       approach='<p>win(used) tries each unused x. If x reaches the total, or the opponent loses after x is taken, the position is winning. Memoise on the mask, since the remaining total follows from the mask. Check first that all numbers together can reach the total at all.</p>',
       time='O(2^m × m)', space='O(2^m)')
t.leet(1406, 'h', 'p_stone3', title='Stone Game III', url='https://leetcode.com/problems/stone-game-iii/', diff='Hard',
       statement='<p>Stones with values (possibly negative) stand in a row. Alice and Bob take turns taking 1, 2 or 3 stones from the front. Return "Alice", "Bob" or "Tie" for perfect play.</p>',
       example='[1,2,3,7]  →  Bob\n[1,2,3,-9]  →  Alice\n[1,2,3,6]  →  Tie',
       hint='lead[i] is the best lead the player to move can get from stone i onwards.',
       approach='<p>For each of the three choices, add the stones taken and subtract the opponent\'s best lead from where they start. Fill from the back. The sign of lead[0] names the winner.</p>',
       time='O(n)', space='O(n)')
t.leet(1563, 'x', 'p_stone5', title='Stone Game V', url='https://leetcode.com/problems/stone-game-v/', diff='Hard',
       statement='<p>Alice splits the row into two non empty parts. Bob throws away the part with the bigger sum, and Alice scores the sum of the part kept (if equal, Alice picks). The game continues on the kept part until one stone is left. Return Alice\'s best total score.</p>',
       example='[6,2,3,4,5,5]  →  18\n[7,7,7,7,7,7,7]  →  28\n[4]  →  0',
       hint='Interval DP: best[i][j] over every cut, with prefix sums for the part sums.',
       approach='<p>For every interval and every cut point, compare the left and right sums. Keep the smaller part, score its sum, and add best on that part. On a tie try both. O(n³) is fine for n up to 500.</p>',
       time='O(n³)', space='O(n²)')
t.leet(913, 'x', 'p_catmouse', title='Cat and Mouse', url='https://leetcode.com/problems/cat-and-mouse/', diff='Hard',
       statement='<p>On an undirected graph the mouse starts at node 1, the cat at node 2 and the hole is node 0. They move in turns, mouse first, and the cat may not enter the hole. The mouse wins in the hole, the cat wins on the mouse, and a repeated position is a draw. Return 1, 2 or 0.</p>',
       example='[[2,5],[3],[0,4,5],[1,4,5],[2,3],[0,2,3]]  →  0\n[[1,3],[0],[3],[0,2]]  →  1',
       hint='Plain recursion can loop forever. Start from the known endings and work backwards.',
       approach='<p>Retrograde analysis. States are (mouse, cat, turn). Mark the endings, then go backwards with a queue. A state is won by the mover if some move reaches a win for them. It is lost if every move loses, which a counter of untried moves tracks. Anything never marked is a draw.</p>',
       time='O(n³)', space='O(n²)')

# ---------------------------------------------------------------- page
PARTS = [
    dict(id='win-lose', emoji='🏁', title='Winning and losing positions', html='''
<p>Twelve sweets sit on a table. Two friends take turns eating 1, 2 or 3 sweets, and whoever takes the last sweet wins. Who wins if both play perfectly? Label every position. A position is <b>losing</b> (L) if every move leads to a winning position for the other player, and <b>winning</b> (W) if at least one move leads to a losing position. 0 sweets is losing, because you cannot move. Fill the table from 0 upwards.</p>
<div class="viz" data-viz="pk" data-pk="gtwl"></div>
<div class="c3" data-k="winlose" data-label="Win and lose table for taking 1 to 3"></div>
<div class="tip">The pattern here is clear: multiples of 4 lose. Your winning move is always to leave the other player a multiple of 4.</div>
'''),
    dict(id='nim', emoji='🔥', title='Nim and the magic of XOR', html='''
<p>In <b>Nim</b> there are several piles. On each turn you take any number of stones from one pile, and whoever takes the last stone wins. Charles Bouton solved it in 1901 with one rule: XOR all the pile sizes together. This is the <b>nim sum</b>. If it is 0, the player to move loses against perfect play. If it is not 0, there is always a move that makes it 0, and that move wins.</p>
<div class="viz" data-viz="pk" data-pk="gtnim"></div>
<div class="c3" data-k="nim" data-label="Nim sum and the winning move"></div>
<span class="eq">nim sum = p₁ ⊕ p₂ ⊕ … ⊕ pₖ &nbsp;&nbsp; winning move: shrink a pile p to p ⊕ (nim sum) whenever that is smaller than p</span>
'''),
    dict(id='grundy', emoji='🧮', title='Sprague-Grundy: every game is secretly Nim', html='''
<p>What if you may only take 1, 3 or 4 stones? The <b>Sprague-Grundy theorem</b> says every such game position behaves exactly like a Nim pile of some size, its <b>Grundy number</b>. The Grundy number of a position is the <b>mex</b> of the Grundy numbers you can move to. mex means "minimum excluded": the smallest whole number not in the set. A position is losing exactly when its Grundy number is 0. To play several games at once, XOR their Grundy numbers, just like Nim.</p>
<div class="viz" data-viz="pk" data-pk="gtgrundy"></div>
<div class="c3" data-k="grundy" data-label="Grundy numbers with mex, and a sum of games"></div>
<span class="eq">g(position) = mex { g(next) for every move } &nbsp;&nbsp;&nbsp; mex{0, 1, 3} = 2</span>
<div class="exam">Roland Sprague (1935) and Patrick Grundy (1939) proved this for impartial games, where both players have the same moves. Chess is not impartial, because each player moves only their own pieces.</div>
'''),
    dict(id='minimax', emoji='🌲', title='Minimax: look ahead at every reply', html='''
<p>In games like tic-tac-toe, both players have different goals. <b>Minimax</b> imagines the whole game tree. At the bottom are final scores. On my turn I pick the move with the <b>highest</b> score, and on your turn you pick the <b>lowest</b>. Working from the bottom up gives the score both of us get with perfect play. It is exactly what chess programs do, but only a few moves deep, with a guess at the bottom.</p>
<div class="viz" data-viz="pk" data-pk="gtminimax"></div>
<div class="c3" data-k="minimax" data-label="Minimax on a small game tree"></div>
<div class="tip">With b moves per turn and d turns, minimax looks at b<sup>d</sup> positions. Chess has about 35 moves per turn, so 6 turns already means about 1.8 billion positions.</div>
'''),
    dict(id='alpha-beta', emoji='✂️', title='Alpha-beta pruning: skip what cannot matter', html='''
<p>Minimax wastes time on moves that can never be chosen. <b>Alpha</b> is the best score the maximiser is already sure of, and <b>beta</b> is the best the minimiser is already sure of. As soon as alpha ≥ beta, the other player would never let the game reach this branch, so we <b>prune</b> it and skip the rest. The answer is exactly the same as minimax, just faster.</p>
<div class="viz" data-viz="pk" data-pk="gtab"></div>
<div class="c3" data-k="alphabeta" data-label="Alpha-beta pruning on the same tree"></div>
<div class="exam">With the best moves tried first, alpha-beta looks at about b<sup>d/2</sup> positions instead of b<sup>d</sup>. That lets a program search about twice as deep in the same time.</div>
'''),
    dict(id='optimal-play', emoji='🪙', title='Optimal play DP: coins from both ends', html='''
<p>Coins lie in a row. Two players take turns taking one coin from either end. Taking the bigger end coin is not always best, because it might uncover an even bigger coin for the other player. Instead, let lead[i][j] be how far ahead the player to move can get on coins i to j. Taking a coin gains its value, and then the other player gets their own best lead on what is left, so we subtract it.</p>
<div class="viz" data-viz="pk" data-pk="gtends"></div>
<div class="c3" data-k="ends" data-label="Lead table for taking coins from either end"></div>
<span class="eq">lead[i][j] = max( coins[i] − lead[i+1][j], &nbsp; coins[j] − lead[i][j−1] )</span>
<div class="tip">Storing the lead instead of each player\'s total makes the formula the same for both players. That trick works in most two player DP problems.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Idea</th></tr>
<tr><td><a href="#lc292">292. Nim Game</a></td><td>Easy</td><td>multiples of 4 lose</td></tr>
<tr><td><a href="#lc1025">1025. Divisor Game</a></td><td>Easy</td><td>win and lose table</td></tr>
<tr><td><a href="#lc877">877. Stone Game</a></td><td>Medium</td><td>lead DP on both ends</td></tr>
<tr><td><a href="#lc1510">1510. Stone Game IV</a></td><td>Medium</td><td>square moves</td></tr>
<tr><td><a href="#lc464">464. Can I Win</a></td><td>Hard</td><td>bitmask of used numbers</td></tr>
<tr><td><a href="#lc1406">1406. Stone Game III</a></td><td>Hard</td><td>lead from the front</td></tr>
<tr><td><a href="#lc1563">1563. Stone Game V</a></td><td>Expert</td><td>interval DP over cuts</td></tr>
<tr><td><a href="#lc913">913. Cat and Mouse</a></td><td>Expert</td><td>work backwards from the endings</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));

  /* ---------- win and lose table ---------- */
  D.gtwl = el => PK.widget(el, {
    title: 'Label every position W or L', sub: 'A position is W if some move reaches an L. It is L if every move reaches a W. Zero sweets is L, because you cannot move.',
    inputs: [{ k: 'n', label: 'Sweets', type: 'num', val: 12, min: 1, max: 20 }, { k: 'm', label: 'Allowed takes', type: 'list', val: '1, 2, 3', w: 120 }],
    random: () => { const s = new Set([1]); while (s.size < rnd(2, 3)) s.add(rnd(2, 5)); return { n: rnd(8, 20), m: [...s].sort((a, b) => a - b).join(', ') }; },
    check: v => { const m = PK.parseList(v.m); return Number.isInteger(v.n) && v.n >= 1 && v.n <= 20 && m && m.length >= 1 && m.length <= 4 && m.every(x => Number.isInteger(x) && x >= 1 && x <= 6) ? '' : 'Sweets from 1 to 20, and 1 to 4 allowed takes from 1 to 6.'; },
    frames: ({ n, m }) => {
      const N = Number(n), moves = [...new Set(PK.parseList(m))].sort((a, b) => a - b), win = [false], F = [];
      const pic = (cls = {}) => [{ t: 'row', label: 'Sweets left (W = the player to move wins)', cells: win.map(w => (w ? 'W' : 'L')).concat(new Array(N + 1 - win.length).fill('')), cls: Object.assign(Object.fromEntries(win.map((w, i) => [i, w ? 'yes' : 'no'])), cls) }];
      F.push({ mood: 'think', msg: '0 sweets: no move is possible, so the player to move has lost. L.', vars: { position: 0 }, layers: pic({ 0: 'no' }) });
      for (let i = 1; i <= N; i++) {
        const opts = moves.filter(k => k <= i), good = opts.find(k => !win[i - k]);
        win.push(good !== undefined);
        const look = Object.fromEntries(opts.map(k => [i - k, 'look']));
        F.push({ mood: good !== undefined ? 'happy' : 'sad', msg: good !== undefined ? `${i}: take ${good} to leave ${i - good}, which is L. So ${i} is <b>W</b>.` : opts.length ? `${i}: every move (${opts.map(k => `to ${i - k}`).join(', ')}) leaves a W. So ${i} is <b>L</b>.` : `${i}: no move is allowed, so ${i} is <b>L</b>.`, vars: { position: i }, layers: pic(Object.assign(look, { [i]: good !== undefined ? 'yes' : 'no' })) });
      }
      const g = moves.find(k => k <= N && !win[N - k]);
      F.push({ mood: 'wow', fx: win[N] ? 'rain' : 'shake', msg: win[N] ? `With ${N} sweets the first player wins: take <b>${g}</b> and keep handing over L positions.` : `With ${N} sweets the first player <b>loses</b> against perfect play. Better to let the friend start.`, vars: { losing: win.map((w, i) => (w ? null : i)).filter(x => x !== null).join(' ') }, layers: pic({ [N]: 'win' }) });
      return F;
    }
  });

  /* ---------- Nim ---------- */
  D.gtnim = el => PK.widget(el, {
    title: 'XOR the piles', sub: 'Write each pile in binary and XOR them. A nim sum of 0 means the player to move loses. Otherwise, one pile can shrink to make it 0.',
    inputs: [{ k: 'p', label: 'Piles', type: 'list', val: '3, 4, 5', w: 140 }],
    random: () => ({ p: Array.from({ length: rnd(2, 4) }, () => rnd(1, 15)) }),
    check: v => { const p = PK.parseList(v.p); return p && p.length >= 2 && p.length <= 4 && p.every(x => Number.isInteger(x) && x >= 0 && x <= 15) ? '' : 'Give 2 to 4 piles from 0 to 15.'; },
    frames: ({ p }) => {
      const piles = PK.parseList(p), F = [];
      let x = 0;
      const pic = (xv, hi = -1) => piles.map((v, i) => ({ t: 'bits', n: 4, v, name: `pile ${i}${hi === i ? ' ⭐' : ''}`, cls: hi === i ? { 0: 'yes', 1: 'yes', 2: 'yes', 3: 'yes' } : {} })).concat([{ t: 'bits', n: 4, v: xv, name: 'nim sum', cls: xv ? {} : { 0: 'win', 1: 'win', 2: 'win', 3: 'win' } }]);
      F.push({ mood: 'think', msg: `Piles ${piles.join(', ')}. Start the nim sum at 0.`, vars: { 'nim sum': 0 }, layers: pic(0) });
      piles.forEach((v, i) => { x ^= v; F.push({ mood: 'work', msg: `XOR in pile ${i} (${v}): each column flips where this pile has a 1. Nim sum is now ${x}.`, vars: { 'nim sum': x }, layers: pic(x, i) }); });
      if (!x) { F.push({ mood: 'sad', fx: 'shake', msg: 'The nim sum is <b>0</b>. Whatever you take, the nim sum becomes non zero and your friend can fix it again. The player to move loses.', vars: { 'nim sum': 0 }, layers: pic(0) }); return F; }
      const i = piles.findIndex(v => (v ^ x) < v), old = piles[i];
      piles[i] = old ^ x;
      F.push({ mood: 'happy', msg: `Pile ${i} has a 1 in the highest 1 column of the nim sum, so ${old} XOR ${x} = ${piles[i]} is smaller. Take ${old - piles[i]} from pile ${i}.`, vars: { take: old - piles[i] }, layers: pic(0, i) });
      F.push({ mood: 'wow', fx: 'rain', msg: `Now the piles are ${piles.join(', ')} and the nim sum is <b>0</b>. The friend is in a losing position.`, vars: { 'nim sum': 0 }, layers: pic(0) });
      return F;
    }
  });

  /* ---------- Grundy ---------- */
  D.gtgrundy = el => PK.widget(el, {
    title: 'Grundy numbers with mex', sub: 'Each position gets the smallest number that none of its moves reach. Zero means losing.',
    inputs: [{ k: 'm', label: 'Allowed takes', type: 'list', val: '1, 3, 4', w: 120 }, { k: 'n', label: 'Up to', type: 'num', val: 12, min: 2, max: 16 }],
    random: () => { const s = new Set([1]); while (s.size < rnd(2, 3)) s.add(rnd(2, 6)); return { m: [...s].sort((a, b) => a - b).join(', '), n: rnd(8, 16) }; },
    check: v => { const m = PK.parseList(v.m); return Number.isInteger(v.n) && v.n >= 2 && v.n <= 16 && m && m.length >= 1 && m.length <= 4 && m.every(x => Number.isInteger(x) && x >= 1 && x <= 8) ? '' : 'Up to 16 positions, and 1 to 4 allowed takes from 1 to 8.'; },
    frames: ({ m, n }) => {
      const moves = [...new Set(PK.parseList(m))].sort((a, b) => a - b), N = Number(n), g = [0], F = [];
      const pic = (cls = {}) => [{ t: 'row', label: 'Grundy number of each position', cells: g.concat(new Array(N + 1 - g.length).fill('')), cls: Object.assign(Object.fromEntries(g.map((x, i) => [i, x ? '' : 'no'])), cls) }];
      F.push({ mood: 'think', msg: 'Position 0 has no moves. mex of nothing is 0.', vars: { position: 0 }, layers: pic({ 0: 'no' }) });
      for (let i = 1; i <= N; i++) {
        const reach = moves.filter(k => k <= i).map(k => g[i - k]), set = new Set(reach);
        let mex = 0; while (set.has(mex)) mex++;
        g.push(mex);
        F.push({ mood: mex ? 'work' : 'sad', msg: `${i}: moves reach Grundy numbers {${[...set].sort((a, b) => a - b).join(', ')}}. The smallest missing number is <b>${mex}</b>${mex ? '' : ', so it is a losing position'}.`, vars: { position: i, grundy: mex }, layers: pic(Object.assign(Object.fromEntries(moves.filter(k => k <= i).map(k => [i - k, 'look'])), { [i]: mex ? 'yes' : 'no' })) });
      }
      const losing = g.map((x, i) => (x ? null : i)).filter(x => x !== null);
      F.push({ mood: 'wow', fx: 'rain', msg: `Losing positions: <b>${losing.join(', ')}</b>. For several piles, XOR their Grundy numbers just like Nim.`, vars: { losing: losing.length }, layers: pic() });
      return F;
    }
  });

  /* ---------- game tree helpers ---------- */
  const treeNodes = () => { const nodes = []; for (let v = 0; v < 15; v++) { const d = Math.floor(Math.log2(v + 1)), k = v - (2 ** d - 1), cnt = 2 ** d; nodes.push([v, Math.round(30 + (k + 0.5) * 420 / cnt), 28 + d * 66, d % 2 === 0 ? '▲' : '▼']); } return nodes; };
  const treeEdges = []; for (let v = 0; v < 7; v++) treeEdges.push([v, 2 * v + 1], [v, 2 * v + 2]);
  const leavesOk = v => { const l = PK.parseList(v.l); return l && l.length === 8 && l.every(x => Number.isInteger(x) && x >= -99 && x <= 99) ? '' : 'Give exactly 8 whole scores from -99 to 99.'; };
  const randLeaves = () => ({ l: Array.from({ length: 8 }, () => rnd(-9, 20)) });

  /* ---------- minimax ---------- */
  D.gtminimax = el => PK.widget(el, {
    title: 'I take the max, you take the min', sub: '▲ is my turn (I pick the biggest), ▼ is your turn (you pick the smallest). Scores come up from the bottom.',
    inputs: [{ k: 'l', label: 'Final scores', type: 'list', val: '3, 5, 6, 9, 1, 2, 0, -1', w: 220 }],
    random: randLeaves, check: leavesOk,
    frames: ({ l }) => {
      const leaves = PK.parseList(l), val = {}, F = [], nodes = treeNodes();
      leaves.forEach((x, i) => { val[7 + i] = x; });
      const pic = (nc = {}, ec = {}) => [{ t: 'graph', label: 'Game tree, ▲ maximiser and ▼ minimiser', w: 480, h: 272, nodes, edges: treeEdges, ncls: nc, ecls: ec, tag: Object.fromEntries(Object.entries(val).map(([v, x]) => [v, String(x)])) }];
      F.push({ mood: 'think', msg: 'The bottom row holds the final scores. We work upwards.', vars: {}, layers: pic() });
      const go = v => {
        if (v >= 7) return val[v];
        const a = go(2 * v + 1), b = go(2 * v + 2), max = Math.floor(Math.log2(v + 1)) % 2 === 0;
        val[v] = max ? Math.max(a, b) : Math.min(a, b);
        const pick = val[v] === a ? 2 * v + 1 : 2 * v + 2;
        F.push({ mood: 'work', msg: `${max ? '▲ I' : '▼ You'} choose between ${a} and ${b}: ${max ? 'the bigger' : 'the smaller'} is <b>${val[v]}</b>.`, vars: { node: v, value: val[v] }, layers: pic({ [v]: 'yes', [2 * v + 1]: 'look', [2 * v + 2]: 'look' }, { [v + '-' + pick]: 'yes' }) });
        return val[v];
      };
      go(0);
      const path = [0]; while (path[path.length - 1] < 7) { const v = path[path.length - 1]; path.push(val[2 * v + 1] === val[v] ? 2 * v + 1 : 2 * v + 2); }
      const ec = {}; for (let i = 0; i + 1 < path.length; i++) ec[path[i] + '-' + path[i + 1]] = 'yes';
      F.push({ mood: 'wow', fx: 'rain', msg: `With perfect play the game ends with score <b>${val[0]}</b>. Minimax looked at all 8 final scores.`, vars: { score: val[0], looked: 8 }, layers: pic(Object.fromEntries(path.map(v => [v, 'win'])), ec) });
      return F;
    }
  });

  /* ---------- alpha-beta ---------- */
  D.gtab = el => PK.widget(el, {
    title: 'Cut the branches nobody will choose', sub: 'Each node carries α (my sure minimum) and β (your sure maximum). When α ≥ β, the rest of that node is skipped.',
    inputs: [{ k: 'l', label: 'Final scores', type: 'list', val: '3, 5, 6, 9, 1, 2, 0, -1', w: 220 }],
    random: randLeaves, check: leavesOk,
    frames: ({ l }) => {
      const leaves = PK.parseList(l), F = [], nodes = treeNodes(), tag = {}, nc = {}, ec = {};
      let looked = 0;
      const show = x => (x === Infinity ? '∞' : x === -Infinity ? '−∞' : x);
      const pic = (extra = {}) => [{ t: 'graph', label: 'Game tree with α and β', w: 480, h: 272, nodes, edges: treeEdges, ncls: Object.assign({}, nc, extra), ecls: Object.assign({}, ec), tag: Object.assign({}, tag) }];
      F.push({ mood: 'think', msg: 'Start at the top with α = −∞ and β = ∞.', vars: { looked: 0 }, layers: pic({ 0: 'look' }) });
      const prune = v => { if (v >= 15) return; nc[v] = 'no'; prune(2 * v + 1); prune(2 * v + 2); };
      const go = (v, a, b) => {
        if (v >= 7) { looked++; tag[v] = String(leaves[v - 7]); nc[v] = 'yes'; return leaves[v - 7]; }
        const max = Math.floor(Math.log2(v + 1)) % 2 === 0;
        let best = max ? -Infinity : Infinity;
        for (const c of [2 * v + 1, 2 * v + 2]) {
          const r = go(c, a, b);
          if (max) { best = Math.max(best, r); a = Math.max(a, best); } else { best = Math.min(best, r); b = Math.min(b, best); }
          tag[v] = `α${show(a)} β${show(b)}`;
          if (a >= b && c === 2 * v + 1) {
            prune(2 * v + 2); ec[v + '-' + (2 * v + 2)] = 'no';
            F.push({ mood: 'wow', fx: 'shake', msg: `At node ${v}: α ${show(a)} ≥ β ${show(b)}. ${max ? 'You' : 'I'} would never let the game come here, so the right branch is <b>pruned</b>.`, vars: { looked }, layers: pic({ [v]: 'sel' }) });
            break;
          }
          F.push({ mood: 'work', msg: `${max ? '▲' : '▼'} node ${v} hears ${r} from node ${c}. Now α = ${show(a)}, β = ${show(b)}.`, vars: { looked }, layers: pic({ [v]: 'look' }) });
        }
        tag[v] = String(best);
        return best;
      };
      const ans = go(0, -Infinity, Infinity);
      F.push({ mood: 'wow', fx: 'rain', msg: `Same answer as minimax, <b>${ans}</b>, after looking at only ${looked} of 8 final scores.`, vars: { score: ans, looked }, layers: pic({ 0: 'win' }) });
      return F;
    }
  });

  /* ---------- coins from both ends ---------- */
  D.gtends = el => PK.widget(el, {
    title: 'How far ahead can the mover get?', sub: 'lead[i][j] for coins i to j: take one end, then subtract the other player\'s best lead on what is left. Short rows first.',
    inputs: [{ k: 'c', label: 'Coins', type: 'list', val: '8, 15, 3, 7', w: 160 }],
    random: () => ({ c: Array.from({ length: rnd(3, 6) }, () => rnd(1, 20)) }),
    check: v => { const c = PK.parseList(v.c); return c && c.length >= 2 && c.length <= 7 && c.every(x => Number.isInteger(x) && x >= 0 && x <= 99) ? '' : 'Give 2 to 7 coins from 0 to 99.'; },
    frames: ({ c }) => {
      const coins = PK.parseList(c), n = coins.length, lead = Array.from({ length: n }, () => new Array(n).fill('')), F = [];
      const pic = (cls = {}, rc = {}) => [{ t: 'row', label: 'Coins', cells: coins.slice(), cls: rc }, { t: 'grid', label: 'lead[i][j]', rows: lead.map(r => r.slice()), rlab: coins.map((_, i) => 'i=' + i), clab: coins.map((_, j) => 'j=' + j), cls }];
      for (let i = 0; i < n; i++) lead[i][i] = coins[i];
      F.push({ mood: 'think', msg: 'One coin left: the mover takes it, so the lead is that coin.', vars: {}, layers: pic(Object.fromEntries(coins.map((_, i) => [i + ',' + i, 'yes']))) });
      for (let len = 2; len <= n; len++) for (let i = 0; i + len - 1 < n; i++) {
        const j = i + len - 1, L = coins[i] - lead[i + 1][j], R = coins[j] - lead[i][j - 1];
        lead[i][j] = Math.max(L, R);
        const rc = {}; for (let k = i; k <= j; k++) rc[k] = 'look'; rc[L >= R ? i : j] = 'yes';
        F.push({ mood: 'work', msg: `Coins ${i} to ${j}: take left ${coins[i]} − ${lead[i + 1][j]} = ${L}, or right ${coins[j]} − ${lead[i][j - 1]} = ${R}. Best lead <b>${lead[i][j]}</b>, by taking the ${L >= R ? 'left' : 'right'} end.`, vars: { lead: lead[i][j] }, layers: pic({ [i + ',' + j]: 'yes', [(i + 1) + ',' + j]: 'look', [i + ',' + (j - 1)]: 'look' }, rc) });
      }
      const total = coins.reduce((a, b) => a + b, 0), first = (total + lead[0][n - 1]) / 2;
      F.push({ mood: 'wow', fx: 'rain', msg: `The first player gets <b>${first}</b> and the second gets ${total - first}, a lead of ${lead[0][n - 1]}.`, vars: { first, second: total - first }, layers: pic({ ['0,' + (n - 1)]: 'win' }) });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Play perfectly by reasoning backwards',
    'panels': [
        {'s': [['e', '🏁'], ['t', 'W / L', {'b': 1}]], 'h': 'Positions', 't': 'W if some move reaches L.', 'more': 'Fill from the end.'},
        {'s': [['e', '🔥'], ['t', 'XOR = 0?', {'b': 1}]], 'h': 'Nim', 't': '0 means the mover loses.', 'more': 'Bouton, 1901.'},
        {'s': [['e', '🧮'], ['t', 'mex', {'b': 1}]], 'h': 'Grundy', 't': 'Every game is a Nim pile.', 'more': 'XOR to combine.'},
        {'s': [['e', '✂️'], ['t', 'α ≥ β', {'b': 1}]], 'h': 'Alpha-beta', 't': 'Same answer, less work.', 'more': 'Minimax made fast.'},
    ],
    'remember': 'Work backwards from the end of the game. A position is good if some move leaves your opponent in a bad one, and two player DPs track the lead, not the totals.',
}

REAL = [
    ['♟️', 'Chess and board game engines', 'Chess programs search with minimax and alpha-beta pruning, and endgame tables are built backwards exactly like Cat and Mouse.'],
    ['🎮', 'Video game opponents', 'Computer players in strategy and puzzle games look a few moves ahead with minimax to choose their move.'],
    ['💼', 'Auctions and economics', 'Game theory in economics studies how people bid and negotiate when everyone plays for themselves.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to game theory for coding. You will label positions as winning or losing, solve Nim with XOR, turn any game into Nim with Grundy numbers, look ahead with minimax, cut work with alpha-beta pruning, and plan perfect play with a DP.'},
    {'id': 'win-lose', 'h': 'Win and lose', 'en': 'A position is winning if some move leads to a losing position for the other player, and losing if every move leads to a winning one. Zero sweets is losing. Fill the table upwards and the pattern appears.'},
    {'id': 'nim', 'h': 'Nim', 'en': 'In Nim, XOR all the pile sizes. If the result is zero, the player to move loses. Otherwise shrink a pile so the XOR becomes zero, and keep doing that until you win.'},
    {'id': 'grundy', 'h': 'Grundy', 'en': 'The Grundy number of a position is the smallest number that none of its moves reach. Zero means losing. Several games played together behave like Nim piles, so XOR their Grundy numbers.'},
    {'id': 'minimax', 'h': 'Minimax', 'en': 'Minimax looks at every possible reply. On my turn I take the highest score, on yours you take the lowest, and the scores rise from the bottom of the game tree to the top.'},
    {'id': 'alpha-beta', 'h': 'Alpha-beta', 'en': 'Alpha is the score the maximiser is sure of, and beta the score the minimiser is sure of. Once alpha reaches beta, that branch can never be chosen, so we skip it and get the same answer faster.'},
    {'id': 'optimal-play', 'h': 'Optimal play', 'en': 'When players take coins from either end, store how far ahead the mover can get. Taking a coin gains its value minus the other player\'s best lead on what is left.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode problems, from the Nim game to cat and mouse. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each game, decide what a position is, find the endings, and work backwards. Ask whether you need a win flag, a Grundy number, or a lead.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'When is a position winning?', 'o': ['When it has many moves', 'When some move leads to a losing position for the other player', 'When every move wins', 'When it is even'], 'a': 1, 'hint': 'You only need one good move.', 'why': 'One move to a losing position is enough to win with perfect play.'},
    {'lv': 'e', 'q': 'Taking 1 to 3 stones, which starting counts lose for the first player?', 'o': ['Odd numbers', 'Multiples of 4', 'Prime numbers', 'None'], 'a': 1, 'hint': 'Fill the table: L W W W L …', 'why': 'From a multiple of 4, every move leaves a non multiple, and the friend returns you to a multiple.'},
    {'lv': 'e', 'q': 'What is the nim sum of piles 1, 2 and 3?', 'o': ['6', '0', '3', '1'], 'a': 1, 'hint': '1 XOR 2 = 3, then 3 XOR 3.', 'why': '1 ⊕ 2 ⊕ 3 = 0, so the player to move loses.'},
    {'lv': 'e', 'q': 'What is mex{0, 1, 3}?', 'o': ['0', '2', '4', '3'], 'a': 1, 'hint': 'The smallest whole number missing.', 'why': '0 and 1 are there, 2 is missing.'},
    {'lv': 'm', 'q': 'In minimax, what does the minimiser choose?', 'o': ['The highest score', 'The lowest score', 'A random move', 'The first move'], 'a': 1, 'hint': 'They play against the maximiser.', 'why': 'The minimiser picks whatever is worst for the maximiser.'},
    {'lv': 'm', 'q': 'Does alpha-beta pruning ever change the answer of minimax?', 'o': ['Yes, it guesses', 'No, it only skips branches that cannot matter', 'Only for chess', 'Only at depth 1'], 'a': 1, 'hint': 'Pruned branches can never be chosen.', 'why': 'It returns exactly the minimax value, just with less work.'},
    {'lv': 'm', 'q': 'Piles 3, 4, 5 have nim sum 2. Which move wins?', 'o': ['Take 2 from pile 3', 'Take 2 from the pile of 3, leaving 1', 'Take 1 from 5', 'Take all of 4'], 'a': 1, 'hint': '3 XOR 2 = 1.', 'why': 'Leaving piles 1, 4, 5 gives 1 ⊕ 4 ⊕ 5 = 0.'},
    {'lv': 'm', 'q': 'Why does the coins DP store the lead rather than each player\'s total?', 'o': ['It uses less memory', 'The same formula then works for whoever is to move', 'Totals are wrong', 'It is faster to print'], 'a': 1, 'hint': 'Players swap roles every turn.', 'why': 'My lead after my move is my coin minus your lead, the same rule for both of us.'},
    {'lv': 'h', 'q': 'The Sprague-Grundy theorem applies to which games?', 'o': ['All games', 'Impartial games, where both players have the same moves and the last move wins', 'Only Nim', 'Games with dice'], 'a': 1, 'hint': 'Chess does not count.', 'why': 'In impartial games every position acts like a Nim pile of its Grundy number.'},
    {'lv': 'h', 'q': 'With the best move ordering, about how many positions does alpha-beta visit?', 'o': ['b^d', 'b^(d/2)', 'd^b', 'b × d'], 'a': 1, 'hint': 'Half the depth in the exponent.', 'why': 'Perfect ordering lets alpha-beta search about twice as deep for the same effort.'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'g = [0, 1, 0, 1, 2]\nprint(g[4] ^ g[3] ^ g[1])', 'o': ['0', '2', '3', '1'], 'a': 1, 'hint': '2 XOR 1 XOR 1.', 'why': '2 ⊕ 1 = 3 and 3 ⊕ 1 = 2, so the combined game is winning.'},
    {'lv': 'h', 'q': 'In Can I Win, why is a bitmask enough as the memo key?', 'o': ['It is shorter', 'The total left is fixed by which numbers are used', 'It is required by LeetCode', 'It is not enough'], 'a': 1, 'hint': 'Can two positions share a mask but have different totals left?', 'why': 'The total left equals the target minus the sum of the used numbers, which the mask already tells us.'},
    {'lv': 'x', 'q': 'Why does Cat and Mouse need working backwards instead of plain recursion?', 'o': ['To use less memory', 'Positions can repeat, so recursion may loop, while backward search only labels proven results', 'It is shorter', 'Recursion is not allowed'], 'a': 1, 'hint': 'A draw happens when a position repeats.', 'why': 'Retrograde analysis starts from known wins and losses and never follows a cycle.'},
    {'lv': 'x', 'q': 'What Grundy number does a Nim pile of size 7 have?', 'o': ['1', '7', '0', '3'], 'a': 1, 'hint': 'From 7 you can reach any size 0 to 6.', 'why': 'mex{0, 1, …, 6} = 7.'},
    {'lv': 'x', 'q': 'A combined game has Grundy numbers 3, 5 and 6. Who wins?', 'o': ['The second player', 'The first player', 'It is a draw', 'Nobody'], 'a': 0, 'hint': '3 XOR 5 XOR 6.', 'why': '3 ⊕ 5 = 6 and 6 ⊕ 6 = 0, so the player to move loses and the second player wins.'},
    {'lv': 'x', 'q': 'In alpha-beta, at a minimiser node with α = 6, the first child returns 5. What happens?', 'o': ['Search the second child', 'β becomes 5, α ≥ β, so the second child is pruned', 'α becomes 5', 'Return 6'], 'a': 1, 'hint': 'The maximiser above already has 6.', 'why': 'This node will be at most 5, which the maximiser will never choose over 6.'},
]

CALC = [
    {'lv': 'e', 'q': 'Taking 1 to 3 stones, how many should you take from 10 to win?', 'ans': '2', 'hint': 'Leave a multiple of 4.', 'steps': ['<span class="eq">10 − 2 = 8</span>']},
    {'lv': 'e', 'q': 'What is the nim sum of piles 3, 4 and 5?', 'ans': '2', 'hint': '3 XOR 4 = 7.', 'steps': ['<span class="eq">3 ⊕ 4 = 7, 7 ⊕ 5 = 2</span>']},
    {'lv': 'm', 'q': 'With moves {1, 3, 4}, what is the Grundy number of 5?', 'ans': '3', 'hint': 'From 5 you reach 4, 2 and 1.', 'steps': ['g(4) = 2, g(2) = 0, g(1) = 1.', '<span class="eq">mex{0, 1, 2} = 3</span>']},
    {'lv': 'm', 'q': 'Leaves 3, 5, 6, 9, 1, 2, 0, −1 under max, min, max levels. What is the minimax value?', 'ans': '5', 'hint': 'Bottom max: 5, 9, 2, 0.', 'steps': ['max pairs: 5, 9, 2, 0.', 'min pairs: 5, 0.', 'max: 5.']},
    {'lv': 'h', 'q': 'Coins 8, 15, 3, 7 from either end. How much does the first player get?', 'ans': '22', 'hint': 'Total 33, lead 11.', 'steps': ['lead[0][3] = 11.', '<span class="eq">(33 + 11) ÷ 2 = 22</span>']},
    {'lv': 'h', 'q': 'A game has 30 moves per turn. How many positions does full minimax check 4 turns deep?', 'ans': '810000', 'hint': '30 to the power 4.', 'steps': ['<span class="eq">30<sup>4</sup> = 810,000</span>']},
    {'lv': 'x', 'q': 'With perfect move ordering, roughly how many positions does alpha-beta check for the same game?', 'ans': '900', 'hint': '30 to the power 2.', 'steps': ['<span class="eq">30<sup>4/2</sup> = 30<sup>2</sup> = 900</span>', 'In practice it is a little more, but far fewer than 810,000.']},
    {'lv': 'x', 'q': 'Can I Win with numbers 1 to 20 uses how many memo states at most?', 'ans': '1048576', 'hint': 'One state per subset of 20 numbers.', 'steps': ['<span class="eq">2<sup>20</sup> = 1,048,576</span>']},
]

TALK = {
    'win-lose': 'Twelve sweets sit on a table, and two friends take turns eating one, two or three of them. Whoever eats the last sweet wins. Who wins if both play perfectly? Here is the trick: label every position as winning or losing for the player about to move. With zero sweets, you cannot move, so that is losing. A position is winning if at least one move leads to a losing position for your friend. It is losing if every move hands your friend a winning position. Fill the labels from zero upwards. One, two and three are winning, because you can eat them all. Four is losing, because any move leaves one, two or three. A pattern appears: every multiple of four loses. So with ten sweets, eat two and leave eight.',
    'nim': 'Nim is the most famous game in this field. There are several piles of stones, and on your turn you take any number of stones from one pile. Whoever takes the last stone wins. In nineteen oh one, Charles Bouton found the complete answer. Write every pile size in binary, and XOR them all together. That number is called the nim sum. If the nim sum is zero, the player to move will lose against perfect play, because every move makes it non zero, and the other player can always make it zero again. If the nim sum is not zero, find a pile that gets smaller when you XOR it with the nim sum, and shrink it to that size. In the animation, piles three, four and five have nim sum two, so the winning move turns three into one.',
    'grundy': 'Nim is special, but many games have stranger rules, like taking only one, three or four stones. The Sprague Grundy theorem says that every such game behaves exactly like a single Nim pile of some size, called its Grundy number. To find it, look at every position you can move to and collect their Grundy numbers. The Grundy number is the mex of that set, the smallest whole number that is missing. A Grundy number of zero means the position is losing. The real power comes when you play several games side by side and choose one game to move in each turn. Just XOR all their Grundy numbers together, exactly as in Nim. In the animation, the losing positions for moves one, three and four are zero, two, seven and nine.',
    'minimax': 'In games like tic tac toe or chess, the two players want opposite things. Minimax imagines every possible future. Picture a tree. At the top is the current position, and each branch is a move. At the very bottom are the final scores. On my turns I will pick the branch with the highest score, and on your turns you will pick the branch with the lowest score for me. Starting from the bottom, each level takes the max or the min of the level below, until the top shows the score that perfect play guarantees. Real chess programs cannot see the end of the game, so they stop a few moves deep and use a guess, called an evaluation, as the score. In the animation, the best guaranteed score is five.',
    'alpha-beta': 'Minimax looks at every branch, even ones that can never be chosen. Alpha beta pruning avoids that waste. While searching, we keep two numbers. Alpha is the score the maximiser is already sure to get somewhere else. Beta is the score the minimiser is already sure to hold the game to. If at some node alpha becomes at least beta, the player above would never let the game reach this node, so the rest of its branches cannot matter. We skip them. The final answer is exactly the same as plain minimax. With good move ordering, alpha beta looks at roughly the square root of the number of positions, which means a computer can search about twice as deep in the same time. In the animation, only five of the eight final scores are ever looked at.',
    'optimal-play': 'Coins lie in a row, and two players take turns taking a coin from either end. Grabbing the bigger end coin can be a mistake, because it may uncover a huge coin for your friend. So we use dynamic programming. For every stretch of coins from i to j, we store the lead, which is how far ahead the player to move can finish. If only one coin is left, the lead is that coin. Otherwise, taking the left coin gains its value, but then your friend moves on the rest and gets their own best lead, so subtract it. Do the same for the right coin, and keep the better choice. Because we store the lead, the same rule works for both players. With coins eight, fifteen, three and seven, the first player gets twenty two.',
    'leetcode': 'Here are eight LeetCode problems for this chapter. The easy ones are the Nim game, where multiples of four lose, and the divisor game, a simple win and lose table. The medium ones are stone game, the lead DP on both ends of a row, and stone game four, where every move removes a square number of stones. The hard ones are can I win, a memo over a bitmask of numbers already used, and stone game three, a lead DP from the front of the row. The expert ones are stone game five, an interval DP that tries every cut, and cat and mouse, which works backwards from the known endings because positions can repeat. Every solution comes in Python, JavaScript, Java and TypeScript, and you can replay each one line by line.',
}

T = t.finish({
    'slug': 'game-theory', 'title': 'Game Theory', 'short': 'Game theory', 'emoji': '♟️', 'topic': 'game-theory', 'prefix': 'dsagame',
    'module': ('🧠', 'Greedy and dynamic programming'),
    'lead': 'Learn to play perfectly by reasoning backwards. Label positions as winning or losing, solve Nim with XOR, turn games into Nim with Grundy numbers, look ahead with minimax, cut the search with alpha-beta pruning, and plan two player moves with a lead DP.',
    'desc': 'Game theory for DSA and coding interviews: winning and losing positions, Nim and the nim sum, Sprague-Grundy numbers and mex, minimax, alpha-beta pruning and optimal play DP with the lead trick, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 25,
    'summary': 'Win and lose tables, Nim with XOR, Sprague-Grundy numbers and mex, minimax game trees, alpha-beta pruning and the lead DP for two player games. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['game theory', 'combinatorial game theory', 'winning position', 'losing position', 'nim', 'nim sum', 'xor', 'sprague grundy', 'grundy number', 'mex', 'impartial game', 'minimax', 'alpha beta pruning', 'game tree', 'optimal play', 'stone game', 'cat and mouse', 'retrograde analysis'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('dynamic-programming-3', 'dynamic-programming-3', '🧮 Dynamic programming 3'),
    'next': ('advanced-strings', 'advanced-strings', '🧵 Advanced strings'),
})
