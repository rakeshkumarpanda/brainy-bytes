# Dynamic programming 3: digit DP, DP on a DAG, expected values, state machines, sum over subsets (SOS)
# and the monotonic deque speed up.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('digitdp', py=r'''
from functools import lru_cache


def count(N, S):
    digits = list(map(int, str(N)))

    @lru_cache(maxsize=None)
    def go(pos, total, tight):
        if total > S:
            return 0                         # already too big, nothing below can fix it
        if pos == len(digits):
            return 1 if total == S else 0
        limit = digits[pos] if tight else 9  # tight: so far we copied N exactly
        ways = 0
        for d in range(limit + 1):
            ways += go(pos + 1, total + d, tight and d == limit)
        return ways

    return go(0, 0, True)


def brute(N, S):
    return sum(1 for x in range(N + 1) if sum(map(int, str(x))) == S)


print("numbers from 0 to 120 with digit sum 5:", count(120, 5), "(brute force:", brute(120, 5), end=")\n")
print("numbers from 0 to 2026 with digit sum 10:", count(2026, 10))
''', js=r'''
function count(N, S) {
  const digits = String(N).split("").map(Number), memo = new Map();
  const go = (pos, total, tight) => {
    if (total > S) return 0;                  // already too big, nothing below can fix it
    if (pos === digits.length) return total === S ? 1 : 0;
    const key = pos + "," + total + "," + tight;
    if (memo.has(key)) return memo.get(key);
    const limit = tight ? digits[pos] : 9;    // tight: so far we copied N exactly
    let ways = 0;
    for (let d = 0; d <= limit; d++) ways += go(pos + 1, total + d, tight && d === limit);
    memo.set(key, ways);
    return ways;
  };
  return go(0, 0, true);
}

function brute(N, S) {
  let c = 0;
  for (let x = 0; x <= N; x++) if (String(x).split("").reduce((s, ch) => s + Number(ch), 0) === S) c++;
  return c;
}

console.log(`numbers from 0 to 120 with digit sum 5: ${count(120, 5)} (brute force: ${brute(120, 5)})`);
console.log("numbers from 0 to 2026 with digit sum 10:", count(2026, 10));
''', java=r'''
import java.util.*;

public class DigitDP {
    static int[] digits;
    static int S;
    static Map<String, Long> memo = new HashMap<>();

    static long go(int pos, int total, boolean tight) {
        if (total > S) return 0;                     // already too big, nothing below can fix it
        if (pos == digits.length) return total == S ? 1 : 0;
        String key = pos + "," + total + "," + tight;
        if (memo.containsKey(key)) return memo.get(key);
        int limit = tight ? digits[pos] : 9;         // tight: so far we copied N exactly
        long ways = 0;
        for (int d = 0; d <= limit; d++) ways += go(pos + 1, total + d, tight && d == limit);
        memo.put(key, ways);
        return ways;
    }

    static long count(int N, int s) {
        digits = String.valueOf(N).chars().map(c -> c - '0').toArray();
        S = s; memo.clear();
        return go(0, 0, true);
    }

    static int brute(int N, int s) {
        int c = 0;
        for (int x = 0; x <= N; x++) { int t = 0; for (char ch : String.valueOf(x).toCharArray()) t += ch - '0'; if (t == s) c++; }
        return c;
    }

    public static void main(String[] args) {
        System.out.println("numbers from 0 to 120 with digit sum 5: " + count(120, 5) + " (brute force: " + brute(120, 5) + ")");
        System.out.println("numbers from 0 to 2026 with digit sum 10: " + count(2026, 10));
    }
}
''', ts=r'''
function count(N: number, S: number): number {
  const digits: number[] = String(N).split("").map(Number), memo = new Map<string, number>();
  const go = (pos: number, total: number, tight: boolean): number => {
    if (total > S) return 0;                  // already too big, nothing below can fix it
    if (pos === digits.length) return total === S ? 1 : 0;
    const key = pos + "," + total + "," + tight;
    if (memo.has(key)) return memo.get(key)!;
    const limit = tight ? digits[pos] : 9;    // tight: so far we copied N exactly
    let ways = 0;
    for (let d = 0; d <= limit; d++) ways += go(pos + 1, total + d, tight && d === limit);
    memo.set(key, ways);
    return ways;
  };
  return go(0, 0, true);
}

function brute(N: number, S: number): number {
  let c = 0;
  for (let x = 0; x <= N; x++) if (String(x).split("").reduce((s, ch) => s + Number(ch), 0) === S) c++;
  return c;
}

console.log(`numbers from 0 to 120 with digit sum 5: ${count(120, 5)} (brute force: ${brute(120, 5)})`);
console.log("numbers from 0 to 2026 with digit sum 10:", count(2026, 10));
''')

t.code('dagdp', py=r'''
from collections import deque

names = ["plan", "buy", "walls", "wiring", "paint", "move in"]
days = [2, 3, 5, 4, 2, 1]
needs = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 5), (4, 5)]   # (a, b): a must finish before b starts
n = len(names)
after = [[] for _ in range(n)]
indeg = [0] * n
for a, b in needs:
    after[a].append(b)
    indeg[b] += 1

finish, came = [0] * n, [-1] * n
q = deque(v for v in range(n) if indeg[v] == 0)
order = []
while q:                                     # Kahn: a task is ready once all its needs are done
    v = q.popleft()
    order.append(v)
    finish[v] += days[v]                     # finish = latest finish of its needs + its own days
    for w in after[v]:
        if finish[v] > finish[w]:
            finish[w], came[w] = finish[v], v
        indeg[w] -= 1
        if indeg[w] == 0:
            q.append(w)

print("order:", [names[v] for v in order])
print("finish day:", finish)
v, path = finish.index(max(finish)), []
while v != -1:
    path.append(names[v])
    v = came[v]
print("critical path:", " -> ".join(reversed(path)), "=", max(finish), "days")
''', js=r'''
const names = ["plan", "buy", "walls", "wiring", "paint", "move in"];
const days = [2, 3, 5, 4, 2, 1];
const needs = [[0, 1], [0, 2], [1, 3], [2, 3], [2, 4], [3, 5], [4, 5]];   // a must finish before b starts
const n = names.length, after = Array.from({ length: n }, () => []), indeg = new Array(n).fill(0);
for (const [a, b] of needs) { after[a].push(b); indeg[b]++; }

const finish = new Array(n).fill(0), came = new Array(n).fill(-1), order = [];
const q = [];
for (let v = 0; v < n; v++) if (indeg[v] === 0) q.push(v);
for (let i = 0; i < q.length; i++) {         // Kahn: a task is ready once all its needs are done
  const v = q[i];
  order.push(v);
  finish[v] += days[v];                       // finish = latest finish of its needs + its own days
  for (const w of after[v]) {
    if (finish[v] > finish[w]) { finish[w] = finish[v]; came[w] = v; }
    if (--indeg[w] === 0) q.push(w);
  }
}

console.log("order:", `[${order.map(v => `'${names[v]}'`).join(", ")}]`);
console.log("finish day:", `[${finish.join(", ")}]`);
const best = Math.max(...finish), path = [];
for (let v = finish.indexOf(best); v !== -1; v = came[v]) path.push(names[v]);
console.log("critical path:", path.reverse().join(" -> "), "=", best, "days");
''', java=r'''
import java.util.*;

public class CriticalPath {
    public static void main(String[] args) {
        String[] names = {"plan", "buy", "walls", "wiring", "paint", "move in"};
        int[] days = {2, 3, 5, 4, 2, 1};
        int[][] needs = {{0, 1}, {0, 2}, {1, 3}, {2, 3}, {2, 4}, {3, 5}, {4, 5}};   // a must finish before b
        int n = names.length;
        List<List<Integer>> after = new ArrayList<>();
        for (int i = 0; i < n; i++) after.add(new ArrayList<>());
        int[] indeg = new int[n], finish = new int[n], came = new int[n];
        Arrays.fill(came, -1);
        for (int[] e : needs) { after.get(e[0]).add(e[1]); indeg[e[1]]++; }
        ArrayDeque<Integer> q = new ArrayDeque<>();
        for (int v = 0; v < n; v++) if (indeg[v] == 0) q.add(v);
        List<String> order = new ArrayList<>();
        while (!q.isEmpty()) {                       // Kahn: a task is ready once all its needs are done
            int v = q.poll();
            order.add("'" + names[v] + "'");
            finish[v] += days[v];                    // latest finish of its needs + its own days
            for (int w : after.get(v)) {
                if (finish[v] > finish[w]) { finish[w] = finish[v]; came[w] = v; }
                if (--indeg[w] == 0) q.add(w);
            }
        }
        System.out.println("order: " + order);
        System.out.println("finish day: " + Arrays.toString(finish));
        int best = Arrays.stream(finish).max().getAsInt(), v = 0;
        while (finish[v] != best) v++;
        List<String> path = new ArrayList<>();
        for (; v != -1; v = came[v]) path.add(names[v]);
        Collections.reverse(path);
        System.out.println("critical path: " + String.join(" -> ", path) + " = " + best + " days");
    }
}
''', ts=r'''
const names: string[] = ["plan", "buy", "walls", "wiring", "paint", "move in"];
const days: number[] = [2, 3, 5, 4, 2, 1];
const needs: number[][] = [[0, 1], [0, 2], [1, 3], [2, 3], [2, 4], [3, 5], [4, 5]];   // a must finish before b
const n = names.length, after: number[][] = Array.from({ length: n }, () => []), indeg: number[] = new Array(n).fill(0);
for (const [a, b] of needs) { after[a].push(b); indeg[b]++; }

const finish: number[] = new Array(n).fill(0), came: number[] = new Array(n).fill(-1), order: number[] = [];
const q: number[] = [];
for (let v = 0; v < n; v++) if (indeg[v] === 0) q.push(v);
for (let i = 0; i < q.length; i++) {         // Kahn: a task is ready once all its needs are done
  const v = q[i];
  order.push(v);
  finish[v] += days[v];                       // finish = latest finish of its needs + its own days
  for (const w of after[v]) {
    if (finish[v] > finish[w]) { finish[w] = finish[v]; came[w] = v; }
    if (--indeg[w] === 0) q.push(w);
  }
}

console.log("order:", `[${order.map(v => `'${names[v]}'`).join(", ")}]`);
console.log("finish day:", `[${finish.join(", ")}]`);
const best = Math.max(...finish), path: string[] = [];
for (let v = finish.indexOf(best); v !== -1; v = came[v]) path.push(names[v]);
console.log("critical path:", path.reverse().join(" -> "), "=", best, "days");
''')

t.code('expect', py=r'''
GOAL = 10
E = [0.0] * (GOAL + 6)                       # E[i] = expected rolls still needed from square i
for i in range(GOAL - 1, -1, -1):            # fill from the end, because E[i] uses E[i + 1..i + 6]
    E[i] = 1 + sum(E[i + k] for k in range(1, 7)) / 6
for i in [9, 8, 4, 0]:
    print(f"from square {i}: {E[i]:.4f} rolls on average")

P = [0.0] * (GOAL + 6)                       # P[i] = chance to land exactly on GOAL from square i
P[GOAL] = 1.0
for i in range(GOAL - 1, -1, -1):
    P[i] = sum(P[i + k] for k in range(1, 7)) / 6
print(f"chance to land exactly on {GOAL}: {P[0]:.4f}")
''', js=r'''
const GOAL = 10;
const E = new Array(GOAL + 6).fill(0);       // E[i] = expected rolls still needed from square i
for (let i = GOAL - 1; i >= 0; i--) {        // fill from the end, because E[i] uses E[i + 1..i + 6]
  let s = 0;
  for (let k = 1; k <= 6; k++) s += E[i + k];
  E[i] = 1 + s / 6;
}
for (const i of [9, 8, 4, 0]) console.log(`from square ${i}: ${E[i].toFixed(4)} rolls on average`);

const P = new Array(GOAL + 6).fill(0);       // P[i] = chance to land exactly on GOAL from square i
P[GOAL] = 1;
for (let i = GOAL - 1; i >= 0; i--) {
  let s = 0;
  for (let k = 1; k <= 6; k++) s += P[i + k];
  P[i] = s / 6;
}
console.log(`chance to land exactly on ${GOAL}: ${P[0].toFixed(4)}`);
''', java=r'''
public class ExpectedRolls {
    public static void main(String[] args) {
        int GOAL = 10;
        double[] E = new double[GOAL + 6];           // E[i] = expected rolls still needed from square i
        for (int i = GOAL - 1; i >= 0; i--) {        // fill from the end, because E[i] uses E[i + 1..i + 6]
            double s = 0;
            for (int k = 1; k <= 6; k++) s += E[i + k];
            E[i] = 1 + s / 6;
        }
        for (int i : new int[]{9, 8, 4, 0}) System.out.printf("from square %d: %.4f rolls on average%n", i, E[i]);

        double[] P = new double[GOAL + 6];           // P[i] = chance to land exactly on GOAL from square i
        P[GOAL] = 1;
        for (int i = GOAL - 1; i >= 0; i--) {
            double s = 0;
            for (int k = 1; k <= 6; k++) s += P[i + k];
            P[i] = s / 6;
        }
        System.out.printf("chance to land exactly on %d: %.4f%n", GOAL, P[0]);
    }
}
''', ts=r'''
const GOAL: number = 10;
const E: number[] = new Array(GOAL + 6).fill(0);   // E[i] = expected rolls still needed from square i
for (let i = GOAL - 1; i >= 0; i--) {        // fill from the end, because E[i] uses E[i + 1..i + 6]
  let s = 0;
  for (let k = 1; k <= 6; k++) s += E[i + k];
  E[i] = 1 + s / 6;
}
for (const i of [9, 8, 4, 0]) console.log(`from square ${i}: ${E[i].toFixed(4)} rolls on average`);

const P: number[] = new Array(GOAL + 6).fill(0);   // P[i] = chance to land exactly on GOAL from square i
P[GOAL] = 1;
for (let i = GOAL - 1; i >= 0; i--) {
  let s = 0;
  for (let k = 1; k <= 6; k++) s += P[i + k];
  P[i] = s / 6;
}
console.log(`chance to land exactly on ${GOAL}: ${P[0].toFixed(4)}`);
''')

t.code('statemachine', py=r'''
prices = [1, 2, 3, 0, 2]
hold, sold, rest = -prices[0], float('-inf'), 0      # money in hand in each state after day 0
print(f"day 0 price {prices[0]}: hold {hold}, sold {sold}, rest {rest}")
for day in range(1, len(prices)):
    p = prices[day]
    hold, sold, rest = (
        max(hold, rest - p),                 # keep holding, or buy today (only after a rest day)
        hold + p,                            # sell today
        max(rest, sold),                     # do nothing (a sale yesterday means a cooldown today)
    )
    print(f"day {day} price {p}: hold {hold}, sold {sold}, rest {rest}")
print("best profit:", max(sold, rest))
''', js=r'''
const prices = [1, 2, 3, 0, 2];
let hold = -prices[0], sold = -Infinity, rest = 0;   // money in hand in each state after day 0
const f = x => (x === -Infinity ? "-inf" : x);
console.log(`day 0 price ${prices[0]}: hold ${hold}, sold ${f(sold)}, rest ${rest}`);
for (let day = 1; day < prices.length; day++) {
  const p = prices[day];
  [hold, sold, rest] = [
    Math.max(hold, rest - p),                 // keep holding, or buy today (only after a rest day)
    hold + p,                                 // sell today
    Math.max(rest, sold),                     // do nothing (a sale yesterday means a cooldown today)
  ];
  console.log(`day ${day} price ${p}: hold ${hold}, sold ${f(sold)}, rest ${rest}`);
}
console.log("best profit:", Math.max(sold, rest));
''', java=r'''
public class StockCooldown {
    public static void main(String[] args) {
        int[] prices = {1, 2, 3, 0, 2};
        int NEG = Integer.MIN_VALUE / 2;
        int hold = -prices[0], sold = NEG, rest = 0;   // money in hand in each state after day 0
        System.out.println("day 0 price " + prices[0] + ": hold " + hold + ", sold -inf, rest " + rest);
        for (int day = 1; day < prices.length; day++) {
            int p = prices[day];
            int h = Math.max(hold, rest - p);            // keep holding, or buy today (only after a rest day)
            int s = hold + p;                            // sell today
            int r = Math.max(rest, sold);                // do nothing (a sale yesterday means a cooldown today)
            hold = h; sold = s; rest = r;
            System.out.println("day " + day + " price " + p + ": hold " + hold + ", sold " + sold + ", rest " + rest);
        }
        System.out.println("best profit: " + Math.max(sold, rest));
    }
}
''', ts=r'''
const prices: number[] = [1, 2, 3, 0, 2];
let hold = -prices[0], sold = -Infinity, rest = 0;   // money in hand in each state after day 0
const f = (x: number): string | number => (x === -Infinity ? "-inf" : x);
console.log(`day 0 price ${prices[0]}: hold ${hold}, sold ${f(sold)}, rest ${rest}`);
for (let day = 1; day < prices.length; day++) {
  const p = prices[day];
  [hold, sold, rest] = [
    Math.max(hold, rest - p),                 // keep holding, or buy today (only after a rest day)
    hold + p,                                 // sell today
    Math.max(rest, sold),                     // do nothing (a sale yesterday means a cooldown today)
  ];
  console.log(`day ${day} price ${p}: hold ${hold}, sold ${f(sold)}, rest ${rest}`);
}
console.log("best profit:", Math.max(sold, rest));
''')

t.code('sos', py=r'''
B = 3                                        # 3 toppings: bit 0 cheese, bit 1 olives, bit 2 onion
votes = [1, 2, 3, 4, 5, 6, 7, 8]             # votes[mask] = people who want exactly that topping set
F = votes[:]
for bit in range(B):                         # add in one topping at a time
    for mask in range(1 << B):
        if mask >> bit & 1:
            F[mask] += F[mask ^ (1 << bit)]  # include the sets that lack this topping
    print(f"after topping {bit}: {F}")

# check one value the slow way: every subset of 0b101
mask, sub, slow = 0b101, 0b101, 0
while True:
    slow += votes[sub]
    if sub == 0:
        break
    sub = (sub - 1) & mask                   # next smaller subset of mask
print("happy with cheese and onion:", F[0b101], "(slow way:", slow, end=")\n")
''', js=r'''
const B = 3;                                  // 3 toppings: bit 0 cheese, bit 1 olives, bit 2 onion
const votes = [1, 2, 3, 4, 5, 6, 7, 8];       // votes[mask] = people who want exactly that topping set
const F = votes.slice();
for (let bit = 0; bit < B; bit++) {           // add in one topping at a time
  for (let mask = 0; mask < 1 << B; mask++)
    if ((mask >> bit) & 1) F[mask] += F[mask ^ (1 << bit)];   // include the sets that lack this topping
  console.log(`after topping ${bit}: [${F.join(", ")}]`);
}

// check one value the slow way: every subset of 0b101
const mask = 0b101;
let sub = mask, slow = 0;
while (true) {
  slow += votes[sub];
  if (sub === 0) break;
  sub = (sub - 1) & mask;                     // next smaller subset of mask
}
console.log(`happy with cheese and onion: ${F[0b101]} (slow way: ${slow})`);
''', java=r'''
import java.util.*;

public class SumOverSubsets {
    public static void main(String[] args) {
        int B = 3;                                   // 3 toppings: bit 0 cheese, bit 1 olives, bit 2 onion
        int[] votes = {1, 2, 3, 4, 5, 6, 7, 8};      // votes[mask] = people who want exactly that set
        int[] F = votes.clone();
        for (int bit = 0; bit < B; bit++) {          // add in one topping at a time
            for (int mask = 0; mask < (1 << B); mask++)
                if (((mask >> bit) & 1) == 1) F[mask] += F[mask ^ (1 << bit)];   // sets that lack this topping
            System.out.println("after topping " + bit + ": " + Arrays.toString(F));
        }
        int mask = 0b101, sub = mask, slow = 0;      // check one value the slow way
        while (true) {
            slow += votes[sub];
            if (sub == 0) break;
            sub = (sub - 1) & mask;                  // next smaller subset of mask
        }
        System.out.println("happy with cheese and onion: " + F[0b101] + " (slow way: " + slow + ")");
    }
}
''', ts=r'''
const B: number = 3;                          // 3 toppings: bit 0 cheese, bit 1 olives, bit 2 onion
const votes: number[] = [1, 2, 3, 4, 5, 6, 7, 8];   // votes[mask] = people who want exactly that set
const F: number[] = votes.slice();
for (let bit = 0; bit < B; bit++) {           // add in one topping at a time
  for (let mask = 0; mask < 1 << B; mask++)
    if ((mask >> bit) & 1) F[mask] += F[mask ^ (1 << bit)];   // include the sets that lack this topping
  console.log(`after topping ${bit}: [${F.join(", ")}]`);
}

// check one value the slow way: every subset of 0b101
const mask: number = 0b101;
let sub = mask, slow = 0;
while (true) {
  slow += votes[sub];
  if (sub === 0) break;
  sub = (sub - 1) & mask;                     // next smaller subset of mask
}
console.log(`happy with cheese and onion: ${F[0b101]} (slow way: ${slow})`);
''')

t.code('dequeopt', py=r'''
from collections import deque

toll = [0, 5, 2, 9, 1, 8, 3, 0]             # pay toll[i] when you land on stone i
K = 3                                        # you can jump 1 to K stones forward
cost = [0] * len(toll)
window = deque([0])                          # stone numbers, their costs rising from front to back
for i in range(1, len(toll)):
    while window[0] < i - K:
        window.popleft()                     # too far back to jump from
    cost[i] = cost[window[0]] + toll[i]      # the front is the cheapest stone in reach
    while window and cost[window[-1]] >= cost[i]:
        window.pop()                         # never better than stone i again
    window.append(i)
    print(f"stone {i}: cost {cost[i]}, window {list(window)}")
print("cheapest trip:", cost[-1])
''', js=r'''
const toll = [0, 5, 2, 9, 1, 8, 3, 0];      // pay toll[i] when you land on stone i
const K = 3;                                  // you can jump 1 to K stones forward
const cost = new Array(toll.length).fill(0);
const stones = [0];                           // stone numbers, their costs rising from front to back
for (let i = 1; i < toll.length; i++) {
  while (stones[0] < i - K) stones.shift();   // too far back to jump from
  cost[i] = cost[stones[0]] + toll[i];        // the front is the cheapest stone in reach
  while (stones.length && cost[stones[stones.length - 1]] >= cost[i]) stones.pop();   // never better again
  stones.push(i);
  console.log(`stone ${i}: cost ${cost[i]}, window [${stones.join(", ")}]`);
}
console.log("cheapest trip:", cost[cost.length - 1]);
''', java=r'''
import java.util.*;

public class DequeDP {
    public static void main(String[] args) {
        int[] toll = {0, 5, 2, 9, 1, 8, 3, 0};      // pay toll[i] when you land on stone i
        int K = 3;                                   // you can jump 1 to K stones forward
        int[] cost = new int[toll.length];
        ArrayDeque<Integer> window = new ArrayDeque<>(List.of(0));   // costs rising from front to back
        for (int i = 1; i < toll.length; i++) {
            while (window.peekFirst() < i - K) window.pollFirst();   // too far back to jump from
            cost[i] = cost[window.peekFirst()] + toll[i];            // the front is the cheapest in reach
            while (!window.isEmpty() && cost[window.peekLast()] >= cost[i]) window.pollLast();   // never better
            window.addLast(i);
            System.out.println("stone " + i + ": cost " + cost[i] + ", window " + window);
        }
        System.out.println("cheapest trip: " + cost[toll.length - 1]);
    }
}
''', ts=r'''
const toll: number[] = [0, 5, 2, 9, 1, 8, 3, 0];   // pay toll[i] when you land on stone i
const K: number = 3;                          // you can jump 1 to K stones forward
const cost: number[] = new Array(toll.length).fill(0);
const stones: number[] = [0];                 // stone numbers, their costs rising from front to back
for (let i = 1; i < toll.length; i++) {
  while (stones[0] < i - K) stones.shift();   // too far back to jump from
  cost[i] = cost[stones[0]] + toll[i];        // the front is the cheapest stone in reach
  while (stones.length && cost[stones[stones.length - 1]] >= cost[i]) stones.pop();   // never better again
  stones.push(i);
  console.log(`stone ${i}: cost ${cost[i]}, window [${stones.join(", ")}]`);
}
console.log("cheapest trip:", cost[cost.length - 1]);
''')

# ---------------------------------------------------------------- practice programs
t.code('p_fee', py=r'''
def max_profit(prices, fee):
    hold, free = -prices[0], 0               # best money while holding a share, or holding nothing
    for p in prices[1:]:
        hold, free = max(hold, free - p), max(free, hold + p - fee)
    return free


print(max_profit([1, 3, 2, 8, 4, 9], 2))
print(max_profit([1, 3, 7, 5, 10, 3], 3))
''', js=r'''
function maxProfit(prices, fee) {
  let hold = -prices[0], free = 0;            // best money while holding a share, or holding nothing
  for (const p of prices.slice(1)) [hold, free] = [Math.max(hold, free - p), Math.max(free, hold + p - fee)];
  return free;
}

console.log(maxProfit([1, 3, 2, 8, 4, 9], 2));
console.log(maxProfit([1, 3, 7, 5, 10, 3], 3));
''', java=r'''
public class StockWithFee {
    static int maxProfit(int[] prices, int fee) {
        int hold = -prices[0], free = 0;             // best money while holding a share, or holding nothing
        for (int i = 1; i < prices.length; i++) {
            int h = Math.max(hold, free - prices[i]), f = Math.max(free, hold + prices[i] - fee);
            hold = h; free = f;
        }
        return free;
    }

    public static void main(String[] args) {
        System.out.println(maxProfit(new int[]{1, 3, 2, 8, 4, 9}, 2));
        System.out.println(maxProfit(new int[]{1, 3, 7, 5, 10, 3}, 3));
    }
}
''', ts=r'''
function maxProfit(prices: number[], fee: number): number {
  let hold = -prices[0], free = 0;            // best money while holding a share, or holding nothing
  for (const p of prices.slice(1)) [hold, free] = [Math.max(hold, free - p), Math.max(free, hold + p - fee)];
  return free;
}

console.log(maxProfit([1, 3, 2, 8, 4, 9], 2));
console.log(maxProfit([1, 3, 7, 5, 10, 3], 3));
''')

t.code('p_knight', py=r'''
def knight_dialer(n):
    MOD = 10 ** 9 + 7
    jumps = [[4, 6], [6, 8], [7, 9], [4, 8], [0, 3, 9], [], [0, 1, 7], [2, 6], [1, 3], [2, 4]]
    ways = [1] * 10                          # numbers of length 1 ending on each key
    for _ in range(n - 1):
        nxt = [0] * 10
        for key in range(10):
            for to in jumps[key]:
                nxt[to] = (nxt[to] + ways[key]) % MOD   # each state is "the key we stand on"
        ways = nxt
    return sum(ways) % MOD


print(knight_dialer(1), knight_dialer(2), knight_dialer(3))
''', js=r'''
function knightDialer(n) {
  const MOD = 1e9 + 7;
  const jumps = [[4, 6], [6, 8], [7, 9], [4, 8], [0, 3, 9], [], [0, 1, 7], [2, 6], [1, 3], [2, 4]];
  let ways = new Array(10).fill(1);           // numbers of length 1 ending on each key
  for (let step = 1; step < n; step++) {
    const nxt = new Array(10).fill(0);
    for (let key = 0; key < 10; key++)
      for (const to of jumps[key]) nxt[to] = (nxt[to] + ways[key]) % MOD;   // state = the key we stand on
    ways = nxt;
  }
  return ways.reduce((a, b) => (a + b) % MOD, 0);
}

console.log(knightDialer(1), knightDialer(2), knightDialer(3));
''', java=r'''
public class KnightDialer {
    static int knightDialer(int n) {
        int MOD = 1_000_000_007;
        int[][] jumps = {{4, 6}, {6, 8}, {7, 9}, {4, 8}, {0, 3, 9}, {}, {0, 1, 7}, {2, 6}, {1, 3}, {2, 4}};
        long[] ways = new long[10];
        java.util.Arrays.fill(ways, 1);              // numbers of length 1 ending on each key
        for (int step = 1; step < n; step++) {
            long[] nxt = new long[10];
            for (int key = 0; key < 10; key++)
                for (int to : jumps[key]) nxt[to] = (nxt[to] + ways[key]) % MOD;   // state = the key we stand on
            ways = nxt;
        }
        long total = 0;
        for (long w : ways) total = (total + w) % MOD;
        return (int) total;
    }

    public static void main(String[] args) {
        System.out.println(knightDialer(1) + " " + knightDialer(2) + " " + knightDialer(3));
    }
}
''', ts=r'''
function knightDialer(n: number): number {
  const MOD = 1e9 + 7;
  const jumps: number[][] = [[4, 6], [6, 8], [7, 9], [4, 8], [0, 3, 9], [], [0, 1, 7], [2, 6], [1, 3], [2, 4]];
  let ways: number[] = new Array(10).fill(1); // numbers of length 1 ending on each key
  for (let step = 1; step < n; step++) {
    const nxt: number[] = new Array(10).fill(0);
    for (let key = 0; key < 10; key++)
      for (const to of jumps[key]) nxt[to] = (nxt[to] + ways[key]) % MOD;   // state = the key we stand on
    ways = nxt;
  }
  return ways.reduce((a, b) => (a + b) % MOD, 0);
}

console.log(knightDialer(1), knightDialer(2), knightDialer(3));
''')

t.code('p_jump6', py=r'''
from collections import deque


def max_result(nums, k):
    score = [0] * len(nums)
    score[0] = nums[0]
    best = deque([0])                        # indices with falling scores, front = best in reach
    for i in range(1, len(nums)):
        if best[0] < i - k:
            best.popleft()
        score[i] = score[best[0]] + nums[i]
        while best and score[best[-1]] <= score[i]:
            best.pop()
        best.append(i)
    return score[-1]


print(max_result([1, -1, -2, 4, -7, 3], 2))
print(max_result([10, -5, -2, 4, 0, 3], 3))
print(max_result([1, -5, -20, 4, -1, 3, -6, -3], 2))
''', js=r'''
function maxResult(nums, k) {
  const score = new Array(nums.length).fill(0), best = [0];   // best: falling scores, front = best in reach
  score[0] = nums[0];
  for (let i = 1; i < nums.length; i++) {
    if (best[0] < i - k) best.shift();
    score[i] = score[best[0]] + nums[i];
    while (best.length && score[best[best.length - 1]] <= score[i]) best.pop();
    best.push(i);
  }
  return score[nums.length - 1];
}

console.log(maxResult([1, -1, -2, 4, -7, 3], 2));
console.log(maxResult([10, -5, -2, 4, 0, 3], 3));
console.log(maxResult([1, -5, -20, 4, -1, 3, -6, -3], 2));
''', java=r'''
import java.util.*;

public class JumpGameVI {
    static int maxResult(int[] nums, int k) {
        int[] score = new int[nums.length];
        score[0] = nums[0];
        ArrayDeque<Integer> best = new ArrayDeque<>(List.of(0));   // falling scores, front = best in reach
        for (int i = 1; i < nums.length; i++) {
            if (best.peekFirst() < i - k) best.pollFirst();
            score[i] = score[best.peekFirst()] + nums[i];
            while (!best.isEmpty() && score[best.peekLast()] <= score[i]) best.pollLast();
            best.addLast(i);
        }
        return score[nums.length - 1];
    }

    public static void main(String[] args) {
        System.out.println(maxResult(new int[]{1, -1, -2, 4, -7, 3}, 2));
        System.out.println(maxResult(new int[]{10, -5, -2, 4, 0, 3}, 3));
        System.out.println(maxResult(new int[]{1, -5, -20, 4, -1, 3, -6, -3}, 2));
    }
}
''', ts=r'''
function maxResult(nums: number[], k: number): number {
  const score: number[] = new Array(nums.length).fill(0), best: number[] = [0];   // front = best in reach
  score[0] = nums[0];
  for (let i = 1; i < nums.length; i++) {
    if (best[0] < i - k) best.shift();
    score[i] = score[best[0]] + nums[i];
    while (best.length && score[best[best.length - 1]] <= score[i]) best.pop();
    best.push(i);
  }
  return score[nums.length - 1];
}

console.log(maxResult([1, -1, -2, 4, -7, 3], 2));
console.log(maxResult([10, -5, -2, 4, 0, 3], 3));
console.log(maxResult([1, -5, -20, 4, -1, 3, -6, -3], 2));
''')

t.code('p_matrix', py=r'''
from functools import lru_cache


def longest_increasing_path(matrix):
    R, C = len(matrix), len(matrix[0])

    @lru_cache(maxsize=None)
    def longest(r, c):                       # arrows only go uphill, so the cells form a DAG
        best = 1
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C and matrix[nr][nc] > matrix[r][c]:
                best = max(best, 1 + longest(nr, nc))
        return best

    return max(longest(r, c) for r in range(R) for c in range(C))


print(longest_increasing_path([[9, 9, 4], [6, 6, 8], [2, 1, 1]]))
print(longest_increasing_path([[3, 4, 5], [3, 2, 6], [2, 2, 1]]))
print(longest_increasing_path([[1]]))
''', js=r'''
function longestIncreasingPath(matrix) {
  const R = matrix.length, C = matrix[0].length;
  const memo = Array.from({ length: R }, () => new Array(C).fill(0));
  const longest = (r, c) => {                 // arrows only go uphill, so the cells form a DAG
    if (memo[r][c]) return memo[r][c];
    let best = 1;
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < R && nc >= 0 && nc < C && matrix[nr][nc] > matrix[r][c]) best = Math.max(best, 1 + longest(nr, nc));
    }
    return (memo[r][c] = best);
  };
  let ans = 0;
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) ans = Math.max(ans, longest(r, c));
  return ans;
}

console.log(longestIncreasingPath([[9, 9, 4], [6, 6, 8], [2, 1, 1]]));
console.log(longestIncreasingPath([[3, 4, 5], [3, 2, 6], [2, 2, 1]]));
console.log(longestIncreasingPath([[1]]));
''', java=r'''
public class LongestIncreasingPathMatrix {
    static int[][] matrix, memo;
    static int R, C;

    static int longest(int r, int c) {               // arrows only go uphill, so the cells form a DAG
        if (memo[r][c] > 0) return memo[r][c];
        int best = 1;
        int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        for (int[] d : dirs) {
            int nr = r + d[0], nc = c + d[1];
            if (nr >= 0 && nr < R && nc >= 0 && nc < C && matrix[nr][nc] > matrix[r][c]) best = Math.max(best, 1 + longest(nr, nc));
        }
        return memo[r][c] = best;
    }

    static int longestIncreasingPath(int[][] m) {
        matrix = m; R = m.length; C = m[0].length; memo = new int[R][C];
        int ans = 0;
        for (int r = 0; r < R; r++) for (int c = 0; c < C; c++) ans = Math.max(ans, longest(r, c));
        return ans;
    }

    public static void main(String[] args) {
        System.out.println(longestIncreasingPath(new int[][]{{9, 9, 4}, {6, 6, 8}, {2, 1, 1}}));
        System.out.println(longestIncreasingPath(new int[][]{{3, 4, 5}, {3, 2, 6}, {2, 2, 1}}));
        System.out.println(longestIncreasingPath(new int[][]{{1}}));
    }
}
''', ts=r'''
function longestIncreasingPath(matrix: number[][]): number {
  const R = matrix.length, C = matrix[0].length;
  const memo: number[][] = Array.from({ length: R }, () => new Array(C).fill(0));
  const longest = (r: number, c: number): number => {   // arrows only go uphill, so the cells form a DAG
    if (memo[r][c]) return memo[r][c];
    let best = 1;
    for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < R && nc >= 0 && nc < C && matrix[nr][nc] > matrix[r][c]) best = Math.max(best, 1 + longest(nr, nc));
    }
    return (memo[r][c] = best);
  };
  let ans = 0;
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) ans = Math.max(ans, longest(r, c));
  return ans;
}

console.log(longestIncreasingPath([[9, 9, 4], [6, 6, 8], [2, 1, 1]]));
console.log(longestIncreasingPath([[3, 4, 5], [3, 2, 6], [2, 2, 1]]));
console.log(longestIncreasingPath([[1]]));
''')

t.code('p_ones', py=r'''
from functools import lru_cache


def count_digit_one(n):
    digits = list(map(int, str(n)))

    @lru_cache(maxsize=None)
    def go(pos, ones, tight):                # ones = how many 1s we have written so far
        if pos == len(digits):
            return ones
        limit = digits[pos] if tight else 9
        return sum(go(pos + 1, ones + (d == 1), tight and d == limit) for d in range(limit + 1))

    return go(0, 0, True)


print(count_digit_one(13), count_digit_one(0), count_digit_one(100))
''', js=r'''
function countDigitOne(n) {
  const digits = String(n).split("").map(Number), memo = new Map();
  const go = (pos, ones, tight) => {          // ones = how many 1s we have written so far
    if (pos === digits.length) return ones;
    const key = pos + "," + ones + "," + tight;
    if (memo.has(key)) return memo.get(key);
    const limit = tight ? digits[pos] : 9;
    let total = 0;
    for (let d = 0; d <= limit; d++) total += go(pos + 1, ones + (d === 1 ? 1 : 0), tight && d === limit);
    memo.set(key, total);
    return total;
  };
  return go(0, 0, true);
}

console.log(countDigitOne(13), countDigitOne(0), countDigitOne(100));
''', java=r'''
import java.util.*;

public class NumberOfDigitOne {
    static int[] digits;
    static Map<String, Integer> memo;

    static int go(int pos, int ones, boolean tight) {   // ones = how many 1s we have written so far
        if (pos == digits.length) return ones;
        String key = pos + "," + ones + "," + tight;
        if (memo.containsKey(key)) return memo.get(key);
        int limit = tight ? digits[pos] : 9, total = 0;
        for (int d = 0; d <= limit; d++) total += go(pos + 1, ones + (d == 1 ? 1 : 0), tight && d == limit);
        memo.put(key, total);
        return total;
    }

    static int countDigitOne(int n) {
        digits = String.valueOf(n).chars().map(c -> c - '0').toArray();
        memo = new HashMap<>();
        return go(0, 0, true);
    }

    public static void main(String[] args) {
        System.out.println(countDigitOne(13) + " " + countDigitOne(0) + " " + countDigitOne(100));
    }
}
''', ts=r'''
function countDigitOne(n: number): number {
  const digits: number[] = String(n).split("").map(Number), memo = new Map<string, number>();
  const go = (pos: number, ones: number, tight: boolean): number => {   // ones written so far
    if (pos === digits.length) return ones;
    const key = pos + "," + ones + "," + tight;
    if (memo.has(key)) return memo.get(key)!;
    const limit = tight ? digits[pos] : 9;
    let total = 0;
    for (let d = 0; d <= limit; d++) total += go(pos + 1, ones + (d === 1 ? 1 : 0), tight && d === limit);
    memo.set(key, total);
    return total;
  };
  return go(0, 0, true);
}

console.log(countDigitOne(13), countDigitOne(0), countDigitOne(100));
''')

t.code('p_soup', py=r'''
from functools import lru_cache


def soup_servings(n):
    if n > 4800:
        return 1.0                           # the answer is within 1e-5 of 1 from here on
    m = (n + 24) // 25                       # work in units of 25 ml

    @lru_cache(maxsize=None)
    def p(a, b):                             # chance A empties first, plus half the chance of a tie
        if a <= 0 and b <= 0:
            return 0.5
        if a <= 0:
            return 1.0
        if b <= 0:
            return 0.0
        return 0.25 * (p(a - 4, b) + p(a - 3, b - 1) + p(a - 2, b - 2) + p(a - 1, b - 3))

    return p(m, m)


print(soup_servings(50), soup_servings(100))
''', js=r'''
function soupServings(n) {
  if (n > 4800) return 1;                     // the answer is within 1e-5 of 1 from here on
  const m = Math.ceil(n / 25), memo = new Map();   // work in units of 25 ml
  const p = (a, b) => {                       // chance A empties first, plus half the chance of a tie
    if (a <= 0 && b <= 0) return 0.5;
    if (a <= 0) return 1;
    if (b <= 0) return 0;
    const key = a * 1000 + b;
    if (!memo.has(key)) memo.set(key, 0.25 * (p(a - 4, b) + p(a - 3, b - 1) + p(a - 2, b - 2) + p(a - 1, b - 3)));
    return memo.get(key);
  };
  return p(m, m);
}

console.log(soupServings(50), soupServings(100));
''', java=r'''
import java.util.*;

public class SoupServings {
    static Map<Integer, Double> memo = new HashMap<>();

    static double p(int a, int b) {                  // chance A empties first, plus half the chance of a tie
        if (a <= 0 && b <= 0) return 0.5;
        if (a <= 0) return 1;
        if (b <= 0) return 0;
        int key = a * 1000 + b;
        if (!memo.containsKey(key)) memo.put(key, 0.25 * (p(a - 4, b) + p(a - 3, b - 1) + p(a - 2, b - 2) + p(a - 1, b - 3)));
        return memo.get(key);
    }

    static double soupServings(int n) {
        if (n > 4800) return 1;                      // the answer is within 1e-5 of 1 from here on
        int m = (n + 24) / 25;                       // work in units of 25 ml
        return p(m, m);
    }

    public static void main(String[] args) {
        System.out.println(soupServings(50) + " " + soupServings(100));
    }
}
''', ts=r'''
function soupServings(n: number): number {
  if (n > 4800) return 1;                     // the answer is within 1e-5 of 1 from here on
  const m = Math.ceil(n / 25), memo = new Map<number, number>();   // work in units of 25 ml
  const p = (a: number, b: number): number => {   // chance A empties first, plus half the chance of a tie
    if (a <= 0 && b <= 0) return 0.5;
    if (a <= 0) return 1;
    if (b <= 0) return 0;
    const key = a * 1000 + b;
    if (!memo.has(key)) memo.set(key, 0.25 * (p(a - 4, b) + p(a - 3, b - 1) + p(a - 2, b - 2) + p(a - 1, b - 3)));
    return memo.get(key)!;
  };
  return p(m, m);
}

console.log(soupServings(50), soupServings(100));
''')

t.code('p_repeated', py=r'''
from functools import lru_cache


def num_dup_digits_at_most_n(n):
    digits = list(map(int, str(n)))

    @lru_cache(maxsize=None)
    def distinct(pos, used, tight, started):     # count numbers whose digits are all different
        if pos == len(digits):
            return 1 if started else 0
        limit = digits[pos] if tight else 9
        total = 0
        for d in range(limit + 1):
            if started and used >> d & 1:
                continue                         # this digit was already used
            now = started or d > 0               # leading zeros do not count as digits
            total += distinct(pos + 1, used | (1 << d) if now else used, tight and d == limit, now)
        return total

    return n - distinct(0, 0, True, False)


print(num_dup_digits_at_most_n(20), num_dup_digits_at_most_n(100), num_dup_digits_at_most_n(1000))
''', js=r'''
function numDupDigitsAtMostN(n) {
  const digits = String(n).split("").map(Number), memo = new Map();
  const distinct = (pos, used, tight, started) => {   // count numbers whose digits are all different
    if (pos === digits.length) return started ? 1 : 0;
    const key = `${pos},${used},${tight},${started}`;
    if (memo.has(key)) return memo.get(key);
    const limit = tight ? digits[pos] : 9;
    let total = 0;
    for (let d = 0; d <= limit; d++) {
      if (started && (used >> d) & 1) continue;       // this digit was already used
      const now = started || d > 0;                   // leading zeros do not count as digits
      total += distinct(pos + 1, now ? used | (1 << d) : used, tight && d === limit, now);
    }
    memo.set(key, total);
    return total;
  };
  return n - distinct(0, 0, true, false);
}

console.log(numDupDigitsAtMostN(20), numDupDigitsAtMostN(100), numDupDigitsAtMostN(1000));
''', java=r'''
import java.util.*;

public class RepeatedDigits {
    static int[] digits;
    static Map<String, Integer> memo;

    static int distinct(int pos, int used, boolean tight, boolean started) {   // all digits different
        if (pos == digits.length) return started ? 1 : 0;
        String key = pos + "," + used + "," + tight + "," + started;
        if (memo.containsKey(key)) return memo.get(key);
        int limit = tight ? digits[pos] : 9, total = 0;
        for (int d = 0; d <= limit; d++) {
            if (started && ((used >> d) & 1) == 1) continue;   // this digit was already used
            boolean now = started || d > 0;                    // leading zeros do not count as digits
            total += distinct(pos + 1, now ? used | (1 << d) : used, tight && d == limit, now);
        }
        memo.put(key, total);
        return total;
    }

    static int numDupDigitsAtMostN(int n) {
        digits = String.valueOf(n).chars().map(c -> c - '0').toArray();
        memo = new HashMap<>();
        return n - distinct(0, 0, true, false);
    }

    public static void main(String[] args) {
        System.out.println(numDupDigitsAtMostN(20) + " " + numDupDigitsAtMostN(100) + " " + numDupDigitsAtMostN(1000));
    }
}
''', ts=r'''
function numDupDigitsAtMostN(n: number): number {
  const digits: number[] = String(n).split("").map(Number), memo = new Map<string, number>();
  const distinct = (pos: number, used: number, tight: boolean, started: boolean): number => {
    if (pos === digits.length) return started ? 1 : 0;   // count numbers whose digits are all different
    const key = `${pos},${used},${tight},${started}`;
    if (memo.has(key)) return memo.get(key)!;
    const limit = tight ? digits[pos] : 9;
    let total = 0;
    for (let d = 0; d <= limit; d++) {
      if (started && (used >> d) & 1) continue;       // this digit was already used
      const now = started || d > 0;                   // leading zeros do not count as digits
      total += distinct(pos + 1, now ? used | (1 << d) : used, tight && d === limit, now);
    }
    memo.set(key, total);
    return total;
  };
  return n - distinct(0, 0, true, false);
}

console.log(numDupDigitsAtMostN(20), numDupDigitsAtMostN(100), numDupDigitsAtMostN(1000));
''')

t.code('p_puzzles', py=r'''
from collections import Counter


def find_num_of_valid_words(words, puzzles):
    count = Counter()
    for w in words:
        mask = 0
        for ch in w:
            mask |= 1 << (ord(ch) - 97)
        count[mask] += 1                     # words with the same letter set share one mask
    ans = []
    for p in puzzles:
        first = 1 << (ord(p[0]) - 97)
        rest = 0
        for ch in p[1:]:
            rest |= 1 << (ord(ch) - 97)
        total, sub = 0, rest
        while True:                          # walk every subset of the other six letters
            total += count[sub | first]      # a valid word must use the first letter
            if sub == 0:
                break
            sub = (sub - 1) & rest
        ans.append(total)
    return ans


print(find_num_of_valid_words(["aaaa", "asas", "able", "ability", "actt", "actor", "access"],
                              ["aboveyz", "abrodyz", "abslute", "absoryz", "actresz", "gaswxyz"]))
''', js=r'''
function findNumOfValidWords(words, puzzles) {
  const count = new Map();
  for (const w of words) {
    let mask = 0;
    for (const ch of w) mask |= 1 << (ch.charCodeAt(0) - 97);
    count.set(mask, (count.get(mask) || 0) + 1);   // words with the same letter set share one mask
  }
  return puzzles.map(p => {
    const first = 1 << (p.charCodeAt(0) - 97);
    let rest = 0;
    for (const ch of p.slice(1)) rest |= 1 << (ch.charCodeAt(0) - 97);
    let total = 0, sub = rest;
    while (true) {                            // walk every subset of the other six letters
      total += count.get(sub | first) || 0;   // a valid word must use the first letter
      if (sub === 0) break;
      sub = (sub - 1) & rest;
    }
    return total;
  });
}

console.log(`[${findNumOfValidWords(["aaaa", "asas", "able", "ability", "actt", "actor", "access"],
  ["aboveyz", "abrodyz", "abslute", "absoryz", "actresz", "gaswxyz"]).join(", ")}]`);
''', java=r'''
import java.util.*;

public class ValidWordsForPuzzles {
    static List<Integer> findNumOfValidWords(String[] words, String[] puzzles) {
        Map<Integer, Integer> count = new HashMap<>();
        for (String w : words) {
            int mask = 0;
            for (char ch : w.toCharArray()) mask |= 1 << (ch - 'a');
            count.merge(mask, 1, Integer::sum);      // words with the same letter set share one mask
        }
        List<Integer> ans = new ArrayList<>();
        for (String p : puzzles) {
            int first = 1 << (p.charAt(0) - 'a'), rest = 0;
            for (char ch : p.substring(1).toCharArray()) rest |= 1 << (ch - 'a');
            int total = 0, sub = rest;
            while (true) {                           // walk every subset of the other six letters
                total += count.getOrDefault(sub | first, 0);   // a valid word must use the first letter
                if (sub == 0) break;
                sub = (sub - 1) & rest;
            }
            ans.add(total);
        }
        return ans;
    }

    public static void main(String[] args) {
        System.out.println(findNumOfValidWords(new String[]{"aaaa", "asas", "able", "ability", "actt", "actor", "access"},
                new String[]{"aboveyz", "abrodyz", "abslute", "absoryz", "actresz", "gaswxyz"}));
    }
}
''', ts=r'''
function findNumOfValidWords(words: string[], puzzles: string[]): number[] {
  const count = new Map<number, number>();
  for (const w of words) {
    let mask = 0;
    for (const ch of w) mask |= 1 << (ch.charCodeAt(0) - 97);
    count.set(mask, (count.get(mask) || 0) + 1);   // words with the same letter set share one mask
  }
  return puzzles.map(p => {
    const first = 1 << (p.charCodeAt(0) - 97);
    let rest = 0;
    for (const ch of p.slice(1)) rest |= 1 << (ch.charCodeAt(0) - 97);
    let total = 0, sub = rest;
    while (true) {                            // walk every subset of the other six letters
      total += count.get(sub | first) || 0;   // a valid word must use the first letter
      if (sub === 0) break;
      sub = (sub - 1) & rest;
    }
    return total;
  });
}

console.log(`[${findNumOfValidWords(["aaaa", "asas", "able", "ability", "actt", "actor", "access"],
  ["aboveyz", "abrodyz", "abslute", "absoryz", "actresz", "gaswxyz"]).join(", ")}]`);
''')

# ---------------------------------------------------------------- practice
t.leet(714, 'e', 'p_fee', title='Best Time to Buy and Sell Stock with Transaction Fee', url='https://leetcode.com/problems/best-time-to-buy-and-sell-stock-with-transaction-fee/', diff='Medium',
       statement='<p>prices[i] is a share price on day i. You may buy and sell as often as you like, holding at most one share, and each sale costs a fee. Return the most profit.</p>',
       example='prices = [1,3,2,8,4,9], fee = 2  →  8\nprices = [1,3,7,5,10,3], fee = 3  →  6',
       hint='Each day you are in one of two states: holding a share or not.',
       approach='<p>A two state machine. hold = max(hold, free − price) buys or keeps holding. free = max(free, hold + price − fee) sells or stays out. Both use yesterday\'s values, so update them together.</p>',
       time='O(n)', space='O(1)')
t.leet(935, 'e', 'p_knight', title='Knight Dialer', url='https://leetcode.com/problems/knight-dialer/', diff='Medium',
       statement='<p>A chess knight stands on a phone keypad and dials a number by jumping n − 1 times. How many different numbers of length n can it dial? Return the answer modulo 10⁹ + 7.</p>',
       example='n = 1  →  10\nn = 2  →  20\nn = 3  →  46',
       hint='The only thing that matters for the future is which key the knight is on.',
       approach='<p>A state machine with 10 states, one per key. ways[key] counts the numbers of the current length ending on that key. Each round, every key passes its count to the keys a knight can jump to. Key 5 has no jumps at all.</p>',
       time='O(n × 10)', space='O(10)')
t.leet(1696, 'm', 'p_jump6', title='Jump Game VI', url='https://leetcode.com/problems/jump-game-vi/', diff='Medium',
       statement='<p>Start at index 0 and jump forward at most k steps at a time until you reach the last index. Your score is the sum of the numbers you land on. Return the highest score.</p>',
       example='nums = [1,-1,-2,4,-7,3], k = 2  →  7\nnums = [10,-5,-2,4,0,3], k = 3  →  17\nnums = [1,-5,-20,4,-1,3,-6,-3], k = 2  →  0',
       hint='score[i] = nums[i] + the best score among the last k indices. Keep that best with a monotonic deque.',
       approach='<p>The deque holds indices whose scores fall from front to back. Drop the front when it is more than k behind, read the best from the front, then pop from the back every score that is no better than the new one. Each index enters and leaves once.</p>',
       time='O(n)', space='O(k)')
t.leet(329, 'm', 'p_matrix', title='Longest Increasing Path in a Matrix', url='https://leetcode.com/problems/longest-increasing-path-in-a-matrix/', diff='Hard',
       statement='<p>Return the length of the longest path in a matrix that only moves up, down, left or right and keeps getting strictly bigger.</p>',
       example='[[9,9,4],[6,6,8],[2,1,1]]  →  4   (1 → 2 → 6 → 9)\n[[3,4,5],[3,2,6],[2,2,1]]  →  4\n[[1]]  →  1',
       hint='Arrows that only go uphill can never form a cycle. So the cells form a DAG.',
       approach='<p>DP on a DAG with memoised depth first search. longest(r, c) is 1 plus the best longest() among bigger neighbours. Each cell is solved once, and the answer is the best over all cells.</p>',
       time='O(R × C)', space='O(R × C)')
t.leet(233, 'h', 'p_ones', title='Number of Digit One', url='https://leetcode.com/problems/number-of-digit-one/', diff='Hard',
       statement='<p>Count the total number of digit 1 appearing in all whole numbers from 0 to n.</p>',
       example='n = 13  →  6   (1, 10, 11 twice, 12, 13)\nn = 0  →  0\nn = 100  →  21',
       hint='Digit DP: write the number one digit at a time, remembering whether you are still copying n exactly.',
       approach='<p>The state is (position, ones written so far, tight). At the end, return the ones written. Each free digit goes from 0 to 9, and a tight digit only up to n\'s digit at that place. A memo keeps it to a few hundred states.</p>',
       time='O(D² × 10) for D digits', space='O(D²)')
t.leet(808, 'h', 'p_soup', title='Soup Servings', url='https://leetcode.com/problems/soup-servings/', diff='Medium',
       statement='<p>Two soups A and B start with n ml each. Each turn one of four servings is chosen with equal chance: (100, 0), (75, 25), (50, 50) or (25, 75) ml from A and B. Return the chance A runs out first plus half the chance both run out together.</p>',
       example='n = 50  →  0.625\nn = 100  →  0.71875',
       hint='Measure in units of 25 ml. For large n the answer is so close to 1 that you can return 1.',
       approach='<p>Probability DP. p(a, b) is the average of the four next states, with 1, 0 or 0.5 at the edges. In units of 25 ml there are few states. For n above 4800 the answer is within 10⁻⁵ of 1, so return 1.</p>',
       time='O(min(n, 4800)²)', space='O(min(n, 4800)²)')
t.leet(1012, 'x', 'p_repeated', title='Numbers With Repeated Digits', url='https://leetcode.com/problems/numbers-with-repeated-digits/', diff='Hard',
       statement='<p>Return how many whole numbers from 1 to n have at least one digit that appears more than once.</p>',
       example='n = 20  →  1   (11)\nn = 100  →  10\nn = 1000  →  262',
       hint='It is easier to count the numbers whose digits are all different, then subtract.',
       approach='<p>Digit DP with the state (position, digits used as a bitmask, tight, started). started stops leading zeros from counting as used digits. The answer is n minus the count of numbers with all different digits.</p>',
       time='O(D × 2¹⁰ × 10)', space='O(D × 2¹⁰)')
t.leet(1178, 'x', 'p_puzzles', title='Number of Valid Words for Each Puzzle', url='https://leetcode.com/problems/number-of-valid-words-for-each-puzzle/', diff='Hard',
       statement='<p>A word is valid for a puzzle if it contains the puzzle\'s first letter and every letter of the word is in the puzzle. Each puzzle has 7 different letters. For each puzzle, count its valid words.</p>',
       example='words = [aaaa, asas, able, ability, actt, actor, access]\npuzzles = [aboveyz, abrodyz, abslute, absoryz, actresz, gaswxyz]\n→  [1, 1, 3, 2, 4, 0]',
       hint='Only the set of letters in a word matters. Turn each word into a bitmask and count the masks.',
       approach='<p>Count words by letter mask. For each puzzle, walk all 2⁶ = 64 subsets of its last six letters with sub = (sub − 1) & rest, add the first letter, and sum the counts. This is the same subset walk used in SOS DP.</p>',
       time='O(total word length + puzzles × 64)', space='O(words)')

# ---------------------------------------------------------------- page
PARTS = [
    dict(id='digit-dp', emoji='🔢', title='Digit DP: counting numbers digit by digit', html='''
<p>How many numbers from 0 to 120 have digits that add up to 5? Checking each number works for 120, but not for 10<sup>18</sup>. <b>Digit DP</b> builds the numbers one digit at a time, from the left. It only needs to remember a few facts: which position we are at, the digit sum so far, and whether we are still <b>tight</b>, which means we have copied N exactly so far and cannot go higher. Once a digit goes below N\'s digit, every later digit is free from 0 to 9.</p>
<div class="viz" data-viz="pk" data-pk="dp3digit"></div>
<div class="c3" data-k="digitdp" data-label="Count numbers up to N with a given digit sum"></div>
<span class="eq">states = positions × sums × 2 (tight or free), so 18 digits need only a few thousand states</span>
<div class="tip">To count in a range [L, R], compute count(R) − count(L − 1). Leading zeros and "digits used so far" are extra facts you can add to the state.</div>
'''),
    dict(id='dag-dp', emoji='🏗️', title='DP on a DAG: the critical path', html='''
<p>Building a house has tasks with fixed lengths, and some tasks must wait for others. The walls wait for the plan, the wiring waits for the walls, and so on. These rules form a <b>DAG</b>, a directed graph with no cycles. A task can start once all the tasks it needs are finished, so its finish day is the latest finish among its needs plus its own days. Process the tasks in <b>topological order</b> and every task\'s needs are always ready. The longest chain is the <b>critical path</b>: any delay on it delays the whole house.</p>
<div class="viz" data-viz="pk" data-pk="dp3dag"></div>
<div class="c3" data-k="dagdp" data-label="Finish days in topological order"></div>
<div class="tip">Every DP is secretly a DAG: the states are nodes and "this answer uses that answer" are the edges. A DP has no cycles exactly because the graph is a DAG.</div>
'''),
    dict(id='expected-value', emoji='🎲', title='Probability and expected value', html='''
<p>In a board game you roll a die and move forward. On average, how many rolls does it take to reach square 10 or beyond? Let E[i] be the expected rolls still needed from square i. One roll is spent, then each of the six results is equally likely, so E[i] is 1 plus the average of E[i + 1] to E[i + 6]. Squares at or past the goal need 0 more rolls. Fill the table from the goal backwards.</p>
<div class="viz" data-viz="pk" data-pk="dp3exp"></div>
<div class="c3" data-k="expect" data-label="Expected rolls and the chance to land exactly"></div>
<span class="eq">E[i] = 1 + (E[i+1] + E[i+2] + … + E[i+6]) ÷ 6 &nbsp;&nbsp;&nbsp; P[i] = (P[i+1] + … + P[i+6]) ÷ 6</span>
<div class="tip">Expected values add up nicely, which is called linearity of expectation. Probability DPs use the same shape with averages instead of minimums.</div>
'''),
    dict(id='state-machine', emoji='📈', title='State machine DP', html='''
<p>A stock trader can hold a share, sell it, or rest. After selling, the trader must rest for a day, a cooldown. On each day the trader is in exactly one of three <b>states</b>: holding, just sold, or resting. For each state we keep the most money possible, and each day\'s values come from the previous day\'s values by the allowed moves. Drawing the states as circles with arrows makes the formulas easy to write.</p>
<div class="viz" data-viz="pk" data-pk="dp3stock"></div>
<div class="c3" data-k="statemachine" data-label="Hold, sold and rest each day"></div>
<span class="eq">hold = max(hold, rest − p) &nbsp;&nbsp; sold = hold + p &nbsp;&nbsp; rest = max(rest, sold)</span>
<div class="tip">The whole family of stock problems, the knight dialer and "no two equal letters in a row" are state machines. Name the states first, then draw the arrows.</div>
'''),
    dict(id='sos', emoji='🍕', title='Sum over subsets (SOS DP)', html='''
<p>A pizza shop has 3 toppings, and votes[mask] counts the people who want exactly the toppings in mask. For every topping set, how many people would be happy with a pizza that has those toppings, meaning their wish is a <b>subset</b> of it? Adding up all subsets of every mask costs 3<sup>n</sup>. <b>SOS DP</b> adds one topping at a time: after handling topping b, F[mask] includes every subset that differs from mask only in the toppings handled so far. That costs n × 2<sup>n</sup>.</p>
<div class="viz" data-viz="pk" data-pk="dp3sos"></div>
<div class="c3" data-k="sos" data-label="Sum over subsets, one bit at a time"></div>
<span class="eq">for each bit b: &nbsp; if mask has b, &nbsp; F[mask] += F[mask without b]</span>
<div class="tip">The loop sub = (sub − 1) &amp; mask walks every subset of mask from largest to 0. It is handy on its own for small masks.</div>
'''),
    dict(id='optimisations', emoji='🚀', title='Speeding up a DP: the monotonic deque', html='''
<p>A frog crosses a pond on stones, jumping 1 to K stones at a time, and pays a toll on each stone it lands on. cost[i] = toll[i] + the smallest cost among the K stones before i. Checking all K each time costs O(n × K). A <b>monotonic deque</b> keeps only stones that could still be the cheapest, with costs rising from front to back. The front is always the answer, so each stone costs O(1) on average.</p>
<div class="viz" data-viz="pk" data-pk="dp3deque"></div>
<div class="c3" data-k="dequeopt" data-label="Cheapest frog trip with a sliding window minimum"></div>
<div class="tw"><table class="jt"><tr><th>Speed up</th><th>When it applies</th><th>Gain</th></tr>
<tr><td>Monotonic deque</td><td>best of a sliding window of earlier states</td><td>O(nK) → O(n)</td></tr>
<tr><td>Convex hull trick</td><td>dp[i] = min over j of (a[j] × x[i] + b[j])</td><td>O(n²) → O(n log n) or O(n)</td></tr>
<tr><td>Divide and conquer optimisation</td><td>the best split point only moves right</td><td>O(k n²) → O(k n log n)</td></tr>
<tr><td>Knuth optimisation</td><td>interval DP with a quadrangle inequality</td><td>O(n³) → O(n²)</td></tr></table></div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Idea</th></tr>
<tr><td><a href="#lc714">714. Best Time to Buy and Sell Stock with Transaction Fee</a></td><td>Easy</td><td>two state machine</td></tr>
<tr><td><a href="#lc935">935. Knight Dialer</a></td><td>Easy</td><td>ten state machine</td></tr>
<tr><td><a href="#lc1696">1696. Jump Game VI</a></td><td>Medium</td><td>monotonic deque</td></tr>
<tr><td><a href="#lc329">329. Longest Increasing Path in a Matrix</a></td><td>Medium</td><td>DP on a DAG</td></tr>
<tr><td><a href="#lc233">233. Number of Digit One</a></td><td>Hard</td><td>digit DP</td></tr>
<tr><td><a href="#lc808">808. Soup Servings</a></td><td>Hard</td><td>probability DP</td></tr>
<tr><td><a href="#lc1012">1012. Numbers With Repeated Digits</a></td><td>Expert</td><td>digit DP with a mask</td></tr>
<tr><td><a href="#lc1178">1178. Number of Valid Words for Each Puzzle</a></td><td>Expert</td><td>bitmasks and subsets</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

  /* ---------- digit DP ---------- */
  D.dp3digit = el => PK.widget(el, {
    title: 'Count numbers by their digits', sub: 'Walk along N from the left. Whenever you pick a smaller digit than N has, the rest of the digits are free, and the table of free digits gives the count at once.',
    inputs: [{ k: 'n', label: 'N', type: 'num', val: 120, min: 0, max: 999 }, { k: 's', label: 'Digit sum', type: 'num', val: 5, min: 0, max: 27 }],
    random: () => ({ n: rnd(10, 999), s: rnd(1, 15) }),
    check: v => (Number.isInteger(v.n) && v.n >= 0 && v.n <= 999 && Number.isInteger(v.s) && v.s >= 0 && v.s <= 27 ? '' : 'N from 0 to 999 and a digit sum from 0 to 27.'),
    frames: ({ n, s }) => {
      const digits = String(n).split('').map(Number), L = digits.length, S = Number(s), F = [];
      const free = [new Array(S + 1).fill(0)]; free[0][0] = 1;   // free[k][t]: k free digits summing to t
      for (let k = 1; k <= L; k++) { free.push(new Array(S + 1).fill(0)); for (let t = 0; t <= S; t++) for (let d = 0; d <= 9 && d <= t; d++) free[k][t] += free[k - 1][t - d]; }
      const table = (hi = {}) => ({ t: 'grid', label: 'Ways for k free digits to add up to t', rows: free.map(r => r.slice()), rlab: free.map((_, k) => 'k=' + k), clab: free[0].map((_, t) => 't=' + t), cls: hi });
      const num = (cls = {}, ptr = {}) => ({ t: 'row', label: 'Digits of N', cells: digits.slice(), cls, ptr });
      F.push({ mood: 'think', msg: `Count numbers from 0 to ${n} whose digits add up to ${S}. First, a small table: how many ways can k free digits add up to t?`, vars: { found: 0 }, layers: [num(), table()] });
      let total = 0, sum = 0;
      for (let p = 0; p < L; p++) {
        const left = L - p - 1;
        for (let d = 0; d < digits[p]; d++) {
          const need = S - sum - d, ways = need >= 0 ? free[left][need] : 0;
          total += ways;
          F.push({ mood: ways ? 'happy' : 'look', msg: `Position ${p}: copy ${digits.slice(0, p).join('') || 'nothing'} then put ${d}, smaller than ${digits[p]}. The last ${left} digit${left === 1 ? ' is' : 's are'} free and must add up to ${need < 0 ? 'less than 0, impossible' : need}: <b>${ways}</b> way${ways === 1 ? '' : 's'}.`, vars: { found: total }, layers: [num({ [p]: 'look' }, { [p]: String(d) }), table(need >= 0 ? { [left + ',' + need]: 'yes' } : {})] });
        }
        sum += digits[p];
        if (sum > S) { F.push({ mood: 'sad', msg: `Copying ${digits[p]} makes the sum ${sum}, already more than ${S}. Staying tight cannot help any more.`, vars: { found: total }, layers: [num({ [p]: 'no' }), table()] }); break; }
        if (p === L - 1 && sum === S) { total++; F.push({ mood: 'happy', msg: `N itself, ${n}, adds up to ${S}, so count it too.`, vars: { found: total }, layers: [num(Object.fromEntries(digits.map((_, i) => [i, 'yes']))), table()] }); }
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `<b>${total}</b> number${total === 1 ? '' : 's'} from 0 to ${n} have digit sum ${S}, found with ${L * 9} table lookups at most.`, vars: { found: total }, layers: [num(), table()] });
      return F;
    }
  });

  /* ---------- critical path ---------- */
  const TASKS = ['plan', 'buy', 'walls', 'wiring', 'paint', 'move in'], NEEDS = [[0, 1], [0, 2], [1, 3], [2, 3], [2, 4], [3, 5], [4, 5]];
  D.dp3dag = el => PK.widget(el, {
    title: 'When can we move in?', sub: 'A task starts when all the tasks it needs are done. Its finish day is the latest finish of its needs plus its own days.',
    inputs: [{ k: 'd', label: 'Days for plan, buy, walls, wiring, paint, move in', type: 'list', val: '2, 3, 5, 4, 2, 1', w: 200 }],
    random: () => ({ d: Array.from({ length: 6 }, () => rnd(1, 9)) }),
    check: v => { const d = PK.parseList(v.d); return d && d.length === 6 && d.every(x => Number.isInteger(x) && x >= 1 && x <= 30) ? '' : 'Give 6 whole numbers of days from 1 to 30.'; },
    frames: ({ d }) => {
      const days = PK.parseList(d), n = 6, F = [], fin = new Array(n).fill(0), came = new Array(n).fill(-1), indeg = new Array(n).fill(0), after = Array.from({ length: n }, () => []);
      NEEDS.forEach(([a, b]) => { after[a].push(b); indeg[b]++; });
      const nodes = [[0, 50, 110, '📝'], [1, 170, 45, '🛒'], [2, 170, 175, '🧱'], [3, 300, 45, '💡'], [4, 300, 175, '🎨'], [5, 420, 110, '🏠']];
      const tags = () => Object.fromEntries(TASKS.map((t, i) => [i, fin[i] ? `${t}: day ${fin[i]}` : `${t} (${days[i]}d)`]));
      const pic = (nc = {}, ec = {}) => [{ t: 'graph', label: 'Tasks and what they wait for', w: 480, h: 230, dir: true, r: 20, nodes, edges: NEEDS, ncls: nc, ecls: ec, tag: tags() }];
      F.push({ mood: 'think', msg: 'Only the plan needs nothing, so it is ready first.', vars: { day: 0 }, layers: pic({ 0: 'look' }) });
      const q = []; for (let v = 0; v < n; v++) if (!indeg[v]) q.push(v);
      for (let i = 0; i < q.length; i++) {
        const v = q[i];
        const start = fin[v];
        fin[v] += days[v];
        F.push({ mood: 'work', msg: `${cap(TASKS[v])} can start on day ${start}${came[v] >= 0 ? ` (waiting for ${TASKS[came[v]]})` : ''}, takes ${days[v]}, finishes on day <b>${fin[v]}</b>.`, vars: { day: fin[v] }, layers: pic({ [v]: 'yes' }, came[v] >= 0 ? { [came[v] + '-' + v]: 'yes' } : {}) });
        for (const w of after[v]) { if (fin[v] > fin[w]) { fin[w] = fin[v]; came[w] = v; } if (--indeg[w] === 0) q.push(w); }
      }
      const path = []; for (let v = 5; v !== -1; v = came[v]) path.push(v); path.reverse();
      const ec = {}; for (let i = 0; i + 1 < path.length; i++) ec[path[i] + '-' + path[i + 1]] = 'yes';
      F.push({ mood: 'wow', fx: 'rain', msg: `Move in on day <b>${fin[5]}</b>. Critical path: ${path.map(v => TASKS[v]).join(' → ')}. A delay on any of these delays everything.`, vars: { days: fin[5] }, layers: pic(Object.fromEntries(path.map(v => [v, 'win'])), ec) });
      return F;
    }
  });

  /* ---------- expected rolls ---------- */
  D.dp3exp = el => PK.widget(el, {
    title: 'How many rolls to reach the goal?', sub: 'Fill from the goal backwards. Each square needs 1 roll plus the average of the next squares a roll can reach.',
    inputs: [{ k: 'g', label: 'Goal square', type: 'num', val: 10, min: 2, max: 14 }, { k: 'f', label: 'Faces on the die', type: 'num', val: 6, min: 2, max: 6 }],
    random: () => ({ g: rnd(4, 14), f: rnd(2, 6) }),
    check: v => (Number.isInteger(v.g) && v.g >= 2 && v.g <= 14 && Number.isInteger(v.f) && v.f >= 2 && v.f <= 6 ? '' : 'A goal from 2 to 14 and a die with 2 to 6 faces.'),
    frames: ({ g, f }) => {
      const G = Number(g), K = Number(f), E = new Array(G + K + 1).fill(0), F = [];
      const pic = (cls = {}) => [{ t: 'bars', label: 'Expected rolls still needed from each square', vals: E.slice(0, G).map(x => +x.toFixed(2)), cls }];
      F.push({ mood: 'think', msg: `From square ${G} or beyond, 0 more rolls. Work backwards from square ${G - 1}.`, vars: {}, layers: pic() });
      for (let i = G - 1; i >= 0; i--) {
        let s = 0; for (let k = 1; k <= K; k++) s += E[i + k];
        E[i] = 1 + s / K;
        F.push({ mood: 'work', msg: `Square ${i}: 1 roll, plus the average of squares ${i + 1} to ${i + K}, which is ${(s / K).toFixed(3)}. So E[${i}] = <b>${E[i].toFixed(3)}</b>.`, vars: { ['E[' + i + ']']: +E[i].toFixed(3) }, layers: pic(Object.assign({ [i]: 'yes' }, Object.fromEntries(Array.from({ length: K }, (_, k) => [i + k + 1, 'look']).filter(([j]) => j < G)))) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `From the start you need <b>${E[0].toFixed(3)}</b> rolls on average to reach square ${G}. The closer you are, the fewer rolls you need.`, vars: { 'E[0]': +E[0].toFixed(3) }, layers: pic({ 0: 'win' }) });
      return F;
    }
  });

  /* ---------- stock state machine ---------- */
  D.dp3stock = el => PK.widget(el, {
    title: 'Hold, sell or rest', sub: 'Three states each day. A sale forces a rest day before the next buy. Each column comes from the column before it.',
    inputs: [{ k: 'p', label: 'Prices', type: 'list', val: '1, 2, 3, 0, 2', w: 200 }],
    random: () => ({ p: Array.from({ length: rnd(4, 8) }, () => rnd(0, 9)) }),
    check: v => { const p = PK.parseList(v.p); return p && p.length >= 2 && p.length <= 9 && p.every(x => Number.isInteger(x) && x >= 0 && x <= 99) ? '' : 'Give 2 to 9 prices from 0 to 99.'; },
    frames: ({ p }) => {
      const pr = PK.parseList(p), n = pr.length, F = [], H = [], S = [], R = [];
      const show = x => (x === -Infinity ? '−∞' : x);
      const pic = (col, hi = {}) => [{ t: 'grid', label: 'Most money in each state at the end of each day', rows: [pr.map(x => '💲' + x), H.map(show), S.map(show), R.map(show)].map(r => r.concat(new Array(n - r.length).fill(''))), rlab: ['price', '📦 hold', '💰 sold', '😴 rest'], clab: pr.map((_, i) => 'day ' + i), cls: Object.assign(col >= 0 ? { ['0,' + col]: 'look' } : {}, hi) }];
      H.push(-pr[0]); S.push(-Infinity); R.push(0);
      F.push({ mood: 'think', msg: `Day 0: buy for ${pr[0]} (hold ${H[0]}), or rest with 0. Nothing to sell yet.`, vars: { best: 0 }, layers: pic(0, { '1,0': 'yes', '3,0': 'yes' }) });
      for (let d = 1; d < n; d++) {
        const h = Math.max(H[d - 1], R[d - 1] - pr[d]), s = H[d - 1] + pr[d], r = Math.max(R[d - 1], S[d - 1]);
        H.push(h); S.push(s); R.push(r);
        F.push({ mood: 'work', msg: `Day ${d}, price ${pr[d]}: hold = max(${show(H[d - 1])}, ${R[d - 1]} − ${pr[d]}) = ${h}. sold = ${H[d - 1]} + ${pr[d]} = ${s}. rest = max(${R[d - 1]}, ${show(S[d - 1])}) = ${r}.`, vars: { best: Math.max(s, r) }, layers: pic(d, { [`1,${d}`]: 'yes', [`2,${d}`]: 'yes', [`3,${d}`]: 'yes' }) });
      }
      const best = Math.max(S[n - 1], R[n - 1]);
      F.push({ mood: 'wow', fx: 'rain', msg: `On the last day you should not be holding a share. Best profit: <b>${best}</b>.`, vars: { best }, layers: pic(-1, { [`${S[n - 1] >= R[n - 1] ? 2 : 3},${n - 1}`]: 'win' }) });
      return F;
    }
  });

  /* ---------- SOS ---------- */
  D.dp3sos = el => PK.widget(el, {
    title: 'Add in one topping at a time', sub: 'Each box is a topping set written in binary (onion, olives, cheese). After all three rounds, each box counts every wish that fits inside its set.',
    inputs: [{ k: 'v', label: 'Votes for 000 to 111', type: 'list', val: '1, 2, 3, 4, 5, 6, 7, 8', w: 220 }],
    random: () => ({ v: Array.from({ length: 8 }, () => rnd(0, 9)) }),
    check: v => { const a = PK.parseList(v.v); return a && a.length === 8 && a.every(x => Number.isInteger(x) && x >= 0 && x <= 99) ? '' : 'Give exactly 8 vote counts from 0 to 99.'; },
    frames: ({ v }) => {
      const votes = PK.parseList(v), Fv = votes.slice(), F = [], names = ['cheese', 'olives', 'onion'];
      const lab = Array.from({ length: 8 }, (_, m) => m.toString(2).padStart(3, '0'));
      const pic = (cls = {}, ptr = {}) => [{ t: 'row', label: 'F[mask], with each mask shown in binary', cells: Fv.slice(), cls, ptr: Object.assign(Object.fromEntries(lab.map((l, i) => [i, l])), ptr), idx: false }];
      F.push({ mood: 'think', msg: 'Start with F = votes. Each box only counts its exact set so far.', vars: { round: 0 }, layers: pic() });
      for (let b = 0; b < 3; b++) {
        for (let m = 0; m < 8; m++) if ((m >> b) & 1) {
          const from = m ^ (1 << b), old = Fv[m];
          Fv[m] += Fv[from];
          F.push({ mood: 'work', msg: `Topping ${names[b]}: set ${lab[m]} also takes in ${lab[from]}, the same set without ${names[b]}. ${old} + ${Fv[from]} = ${Fv[m]}.`, vars: { round: b + 1 }, layers: pic({ [m]: 'yes', [from]: 'look' }) });
        }
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Done in 3 × 4 = 12 additions. For example ${lab[5]} (cheese and onion) makes <b>${Fv[5]}</b> people happy: ${[0, 1, 4, 5].map(m => votes[m]).join(' + ')}.`, vars: { additions: 12 }, layers: pic({ 5: 'win', 0: 'look', 1: 'look', 4: 'look' }) });
      return F;
    }
  });

  /* ---------- monotonic deque ---------- */
  D.dp3deque = el => PK.widget(el, {
    title: 'The frog and the cheapest stone in reach', sub: 'The deque keeps stones whose costs rise from front to back. The front is the cheapest stone the frog can jump from.',
    inputs: [{ k: 't', label: 'Tolls', type: 'list', val: '0, 5, 2, 9, 1, 8, 3, 0', w: 200 }, { k: 'k', label: 'Longest jump', type: 'num', val: 3, min: 1, max: 5 }],
    random: () => ({ t: [0].concat(Array.from({ length: rnd(5, 8) }, () => rnd(0, 9))), k: rnd(2, 4) }),
    check: v => { const t = PK.parseList(v.t); return t && t.length >= 2 && t.length <= 10 && t.every(x => Number.isInteger(x) && x >= 0 && x <= 99) && Number.isInteger(v.k) && v.k >= 1 && v.k <= 5 ? '' : 'Give 2 to 10 tolls from 0 to 99 and a jump from 1 to 5.'; },
    frames: ({ t, k }) => {
      const toll = PK.parseList(t), K = Number(k), n = toll.length, cost = [0], dq = [0], F = [];
      const pic = (cls = {}) => [{ t: 'row', label: 'Cost to reach each stone', cells: toll.map((_, i) => (i < cost.length ? cost[i] : '')), cls, tag: Object.fromEntries(toll.map((x, i) => [i, '🪙' + x])) }, { t: 'row', label: 'Deque of stones (front on the left)', cells: dq.slice(), idx: false }];
      F.push({ mood: 'think', msg: `The frog starts on stone 0 for free and can jump up to ${K} stones.`, vars: { stone: 0 }, layers: pic({ 0: 'yes' }) });
      for (let i = 1; i < n; i++) {
        const dropped = []; while (dq[0] < i - K) dropped.push(dq.shift());
        cost.push(cost[dq[0]] + toll[i]);
        const popped = []; while (dq.length && cost[dq[dq.length - 1]] >= cost[i]) popped.push(dq.pop());
        dq.push(i);
        F.push({ mood: 'work', msg: `${dropped.length ? `Stone${dropped.length > 1 ? 's' : ''} ${dropped.join(', ')} ${dropped.length > 1 ? 'are' : 'is'} out of reach. ` : ''}Stone ${i}: cheapest in reach costs ${cost[i] - toll[i]}, plus toll ${toll[i]} = <b>${cost[i]}</b>.${popped.length ? ` Pop ${popped.join(', ')} from the back, never cheaper again.` : ''}`, vars: { stone: i, cost: cost[i] }, layers: pic({ [i]: 'yes', [i - 1 >= 0 ? cost.indexOf(cost[i] - toll[i], Math.max(0, i - K)) : 0]: 'look' }) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Cheapest trip to the last stone: <b>${cost[n - 1]}</b>. Each stone entered and left the deque at most once.`, vars: { cost: cost[n - 1] }, layers: pic({ [n - 1]: 'win' }) });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Name the state, then let the table do the work',
    'panels': [
        {'s': [['e', '🔢'], ['t', 'pos, sum, tight', {'b': 1}]], 'h': 'Digit DP', 't': 'Count up to 10¹⁸.', 'more': 'Free digits after a drop.'},
        {'s': [['e', '🏗️'], ['t', 'topo order', {'b': 1}]], 'h': 'DAG DP', 't': 'Critical path.', 'more': 'Every DP is a DAG.'},
        {'s': [['e', '🎲'], ['t', '1 + average', {'b': 1}]], 'h': 'Expected value', 't': 'Fill backwards.', 'more': 'Probabilities too.'},
        {'s': [['e', '📈'], ['t', 'hold / sold / rest', {'b': 1}]], 'h': 'State machine', 't': 'Draw the arrows.', 'more': 'Then write formulas.'},
    ],
    'remember': 'Hard DPs are ordinary DPs with a cleverer state: a tight flag, a topological order, an average, a named mode, a bitmask, or a deque to find the best quickly.',
}

REAL = [
    ['🏗️', 'Project planning', 'Builders and software teams use the critical path method to find which tasks decide the finish date.'],
    ['🎰', 'Games and insurance', 'Game designers and insurers compute expected values and probabilities with exactly these backward tables.'],
    ['📊', 'Trading systems', 'Rules like cooldowns and fees turn trading strategies into state machines that a DP can optimise.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to dynamic programming, part three. Here the state gets cleverer. You will count numbers digit by digit, plan along a DAG, compute expected values, run state machines, sum over subsets and speed up a DP with a deque.'},
    {'id': 'digit-dp', 'h': 'Digit DP', 'en': 'Digit DP builds numbers from the left, one digit at a time, remembering the position, a running fact like the digit sum, and whether we are still copying N exactly. After the first smaller digit, everything else is free.'},
    {'id': 'dag-dp', 'h': 'DAG DP', 'en': 'When tasks wait for other tasks, process them in topological order. Each finish day is the latest finish among its needs plus its own days. The longest chain is the critical path.'},
    {'id': 'expected-value', 'h': 'Expected value', 'en': 'The expected rolls from a square is one, plus the average over all next squares. Fill the table from the goal backwards, because each square depends on the squares after it.'},
    {'id': 'state-machine', 'h': 'State machine', 'en': 'Name the states, like holding a share, just sold, or resting, then write how each state can be reached from the day before. Each day is one small step.'},
    {'id': 'sos', 'h': 'SOS DP', 'en': 'Sum over subsets adds in one bit at a time. After all bits, each mask holds the total of all its subsets, in n times two to the n steps instead of three to the n.'},
    {'id': 'optimisations', 'h': 'Speed ups', 'en': 'When each state needs the best of a sliding window of earlier states, a monotonic deque gives it in constant time on average. Other speed ups include the convex hull trick, divide and conquer, and Knuth\'s optimisation.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode problems, from the stock with a fee to valid words for each puzzle. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each problem, first write down what a state must remember. Once the state is right, the formulas usually follow.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'In digit DP, what does "tight" mean?', 'o': ['The number is small', 'So far we copied N exactly, so the next digit cannot exceed N\'s digit', 'All digits are equal', 'The sum is too big'], 'a': 1, 'hint': 'Can we still go above N?', 'why': 'Once a digit is smaller than N\'s digit, later digits are free from 0 to 9.'},
    {'lv': 'e', 'q': 'In what order are DAG DP states processed?', 'o': ['Random', 'Topological order', 'Alphabetical', 'Largest first'], 'a': 1, 'hint': 'Needs come before the tasks that wait for them.', 'why': 'Topological order guarantees every state\'s inputs are already solved.'},
    {'lv': 'e', 'q': 'What is the critical path?', 'o': ['The shortest chain of tasks', 'The longest chain, which decides the finish date', 'The first task', 'Any path'], 'a': 1, 'hint': 'A delay on it delays everything.', 'why': 'The project cannot finish before its longest chain of dependent tasks.'},
    {'lv': 'e', 'q': 'How many states does the stock with cooldown use per day?', 'o': ['1', '3', '5', '10'], 'a': 1, 'hint': 'Hold, sold, rest.', 'why': 'Each day the trader is holding, has just sold, or is resting.'},
    {'lv': 'm', 'q': 'From square 9 with goal 10 and a six sided die, how many rolls are expected?', 'o': ['0', '1', '6', '3.5'], 'a': 1, 'hint': 'Any roll reaches 10 or beyond.', 'why': 'One roll always finishes, so E[9] = 1.'},
    {'lv': 'm', 'q': 'How many digit DP states for numbers up to 10¹⁸ with digit sums up to 162?', 'o': ['About 10¹⁸', 'About 19 × 163 × 2', '162', '2'], 'a': 1, 'hint': 'position × sum × tight.', 'why': 'Roughly 6,000 states, each trying 10 digits.'},
    {'lv': 'm', 'q': 'In SOS DP, what does F[mask] hold at the end?', 'o': ['votes[mask] only', 'The sum of votes over every subset of mask', 'The number of bits in mask', 'The largest vote'], 'a': 1, 'hint': 'Sum over subsets.', 'why': 'Each bit round adds the sets missing that bit, so all subsets get included.'},
    {'lv': 'm', 'q': 'In the frog problem, why can a stone be popped from the back of the deque?', 'o': ['It is too far away', 'A newer stone is at least as cheap and stays in reach longer', 'It has toll 0', 'The deque is full'], 'a': 1, 'hint': 'Compare an older, dearer stone with a newer, cheaper one.', 'why': 'The older stone can never again be the cheapest in reach.'},
    {'lv': 'h', 'q': 'To count numbers in [L, R] with digit DP you compute…', 'o': ['count(R) + count(L)', 'count(R) − count(L − 1)', 'count(R − L)', 'count(L) − count(R)'], 'a': 1, 'hint': 'Prefix counts.', 'why': 'Numbers up to R minus numbers below L leaves exactly [L, R].'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'mask, sub, n = 0b110, 0b110, 0\nwhile True:\n    n += 1\n    if sub == 0:\n        break\n    sub = (sub - 1) & mask\nprint(n)', 'o': ['2', '4', '6', '8'], 'a': 1, 'hint': 'How many subsets does a two bit mask have?', 'why': 'The loop visits 110, 100, 010 and 000, four subsets.'},
    {'lv': 'h', 'q': 'Why does every DP form a DAG?', 'o': ['Because of memory', 'States depend on other states with no cycles, or the recursion would never end', 'Because arrays are linear', 'It does not'], 'a': 1, 'hint': 'Think of the dependency arrows.', 'why': 'If a state depended on itself through others, there would be no order to compute it.'},
    {'lv': 'h', 'q': 'For Soup Servings, why can the answer be 1 for large n?', 'o': ['The rules change', 'A is served more on average, so the chance quickly gets within 10⁻⁵ of 1', 'It is a guess', 'n is capped'], 'a': 1, 'hint': 'Average serving from A is 62.5 ml, from B 37.5 ml.', 'why': 'A empties faster on average, and past about 4800 ml the answer rounds to 1.'},
    {'lv': 'x', 'q': 'What is the cost of SOS DP over n bits?', 'o': ['O(3ⁿ)', 'O(n × 2ⁿ)', 'O(n²)', 'O(2ⁿ)'], 'a': 1, 'hint': 'n rounds over 2ⁿ masks.', 'why': 'Each of n bits touches every mask once.'},
    {'lv': 'x', 'q': 'The convex hull trick applies when dp[i] is…', 'o': ['a sum of all earlier values', 'the minimum over j of a line a[j] × x[i] + b[j]', 'a product of digits', 'always zero'], 'a': 1, 'hint': 'Each earlier state behaves like a straight line.', 'why': 'Keeping only lines on the lower hull lets each query find the best line quickly.'},
    {'lv': 'x', 'q': 'For Numbers With Repeated Digits, why add a "started" flag?', 'o': ['To count faster', 'Leading zeros must not mark 0 as used', 'To handle negatives', 'It is not needed'], 'a': 1, 'hint': 'Is 007 using the digit 0 twice?', 'why': 'Before the first non zero digit, zeros are padding, not real digits.'},
    {'lv': 'x', 'q': 'Knuth\'s optimisation speeds up which kind of DP?', 'o': ['Digit DP', 'Interval DP such as optimal merging, from O(n³) to O(n²)', 'Tree DP', 'Bitmask DP'], 'a': 1, 'hint': 'The best split point is monotone.', 'why': 'With the quadrangle inequality, the best split for [i, j] lies between those for [i, j − 1] and [i + 1, j].'},
]

CALC = [
    {'lv': 'e', 'q': 'How many numbers from 0 to 99 have digits that add up to 3?', 'ans': '4', 'hint': '03, 12, 21, 30.', 'steps': ['Two free digits that sum to 3: (0,3), (1,2), (2,1), (3,0).']},
    {'lv': 'e', 'q': 'Tasks plan (2 days) then walls (5) then wiring (4) then move in (1). When can you move in?', 'ans': '12', 'hint': 'Add the chain.', 'steps': ['<span class="eq">2 + 5 + 4 + 1 = 12</span>']},
    {'lv': 'm', 'q': 'With goal 10 and a six sided die, what is E[8]? Give 4 decimals.', 'ans': '1.1667', 'hint': 'Only rolling a 1 leaves you short, on square 9.', 'steps': ['<span class="eq">E[8] = 1 + E[9] ÷ 6 = 1 + 1 ÷ 6 ≈ 1.1667</span>']},
    {'lv': 'm', 'q': 'Prices [1, 2, 3, 0, 2] with a one day cooldown. What is the best profit?', 'ans': '3', 'hint': 'Buy 1 sell 2, rest, buy 0 sell 2.', 'steps': ['Buy at 1, sell at 2: +1.', 'Rest on the 0 day? No: sell at 2 on day 1, rest day 2, buy at 0 on day 3, sell at 2 on day 4: +1 +2 = 3.']},
    {'lv': 'h', 'q': 'SOS DP over 20 bits does about how many additions?', 'ans': '10485760', 'hint': 'n × 2ⁿ ÷ 2, since only half the masks have each bit.', 'steps': ['<span class="eq">20 × 2<sup>20</sup> ÷ 2 = 20 × 524,288 = 10,485,760</span>']},
    {'lv': 'h', 'q': 'A frog has 1,000,000 stones and jumps up to 1,000. About how many deque operations does it take at most?', 'ans': '2000000', 'hint': 'Each stone goes in once and out once.', 'steps': ['At most one push and one pop per stone.', '<span class="eq">2 × 1,000,000 = 2,000,000</span>', 'Checking all 1,000 each time would be 10<sup>9</sup>.']},
    {'lv': 'x', 'q': 'How many numbers from 1 to 1000 have at least one repeated digit?', 'ans': '262', 'hint': 'Count the all different ones: 9 + 81 + 648.', 'steps': ['All different: 9 one digit, 9 × 9 = 81 two digit, 9 × 9 × 8 = 648 three digit.', '1000 has repeated zeros.', '<span class="eq">1000 − (9 + 81 + 648) = 262</span>']},
    {'lv': 'x', 'q': 'A puzzle has 7 letters. How many letter sets does the subset walk visit for it?', 'ans': '64', 'hint': 'The first letter is always in, the other 6 are in or out.', 'steps': ['<span class="eq">2<sup>6</sup> = 64</span>']},
]

TALK = {
    'digit-dp': 'How many numbers from zero to one hundred and twenty have digits that add up to five? We could check each one, but that fails for numbers with eighteen digits. Digit DP builds numbers one digit at a time from the left. It remembers three things: which position we are at, the digit sum so far, and whether we are still tight. Tight means we have copied N exactly so far, so the next digit cannot go above N\'s digit. The moment we choose a smaller digit, we are free, and every later digit can be anything from zero to nine. So the counting splits into simple pieces: copy N\'s first digits, drop below at one position, then fill the rest freely. A small table tells how many ways the free digits can reach the sum we still need. In the animation, the answer is eight.',
    'dag-dp': 'Building a house has tasks that wait for other tasks. The walls wait for the plan, the wiring waits for the walls, and moving in waits for everything. These rules form a directed graph with no cycles, a DAG. Each task can start only when all the tasks it needs are finished. So its finish day is the latest finish day among its needs, plus its own days. If we handle the tasks in topological order, every need is already solved when we reach a task. The longest chain of tasks is called the critical path, and it decides the moving in day. Speeding up a task off that path changes nothing. In fact, every dynamic programming table is a DAG, where each state points to the states it uses.',
    'expected-value': 'In a board game you roll a die and move forward. How many rolls does it take, on average, to reach square ten? Call that number E of the square. From square ten or beyond, it is zero. From any other square, you spend one roll, and then each of the six results is equally likely. So E of a square is one, plus the average of E for the next six squares. Since every square depends on squares after it, we fill the table from the goal backwards. From square nine, any roll finishes, so one roll. From square zero it works out to about three point three two. A probability table works the same way, using the average of the next squares without adding one. The animation shows the bars growing as we move away from the goal.',
    'state-machine': 'Some problems are about modes rather than places. A stock trader can be holding a share, can have just sold, or can be resting. After a sale the rules force a rest day. For each day and each mode, we keep the most money possible. Holding today means we held yesterday, or we were resting yesterday and buy today. Sold today means we held yesterday and sell at today\'s price. Resting today means we rested yesterday or sold yesterday. Each day is a small step from the day before, so the whole thing runs in one pass with three numbers. The trick is to name the modes first and draw arrows between them. Then the formulas simply read the arrows. In the animation, watch the table fill one column per day.',
    'sos': 'A pizza shop asks people which toppings they want. For every possible pizza, we want to know how many people would be happy with it, meaning everything they asked for is on the pizza. That is a sum over subsets. Each topping set is a mask of bits. Adding all subsets of every mask directly costs three to the n steps. Sum over subsets DP is smarter. It handles one topping at a time. In the round for cheese, every set that has cheese adds in the count of the same set without cheese. After the rounds for all three toppings, each box has collected every subset. That takes n times two to the n steps. In the animation, the set with cheese and onion ends up with the votes of four smaller sets.',
    'optimisations': 'Some DPs are right but slow. A frog crosses a pond, jumping one to K stones at a time, and pays a toll on each stone it lands on. The cost of a stone is its toll plus the cheapest cost among the K stones before it. Looking at all K every time is slow when K is large. A monotonic deque keeps only stones that might still be the cheapest, with costs rising from front to back. When a new stone is at least as cheap as the stones at the back, those stones can never win again, so we pop them. Stones that fall out of reach leave from the front. The front is always the answer. Other well known speed ups include the convex hull trick and Knuth\'s optimisation, listed in the table.',
    'leetcode': 'Here are eight LeetCode problems for this chapter. The easy ones are the stock with a transaction fee, a two state machine, and the knight dialer, a ten state machine where each state is the key the knight stands on. The medium ones are jump game six, solved with a monotonic deque, and the longest increasing path in a matrix, which is DP on a DAG because uphill moves never loop. The hard ones are the number of digit one, a digit DP, and soup servings, a probability DP. The expert ones are numbers with repeated digits, a digit DP with a mask of used digits, and valid words for each puzzle, which walks all subsets of six letters. Every solution comes in Python, JavaScript, Java and TypeScript.',
}

T = t.finish({
    'slug': 'dynamic-programming-3', 'title': 'Dynamic Programming 3', 'short': 'Dynamic programming 3', 'emoji': '🧮', 'topic': 'dynamic-programming-3', 'prefix': 'dsadp3',
    'module': ('🧠', 'Greedy and dynamic programming'),
    'lead': 'Give your DP a cleverer state. Count numbers digit by digit, plan along a DAG, compute expected values and probabilities, run state machines, sum over subsets and speed up a DP with a monotonic deque.',
    'desc': 'Advanced dynamic programming in DSA: digit DP, DP on a DAG and the critical path, probability and expected value DP, state machine DP, sum over subsets (SOS) DP, monotonic deque optimisation and an overview of the convex hull trick and Knuth optimisation, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 30,
    'summary': 'Digit DP with a tight flag, critical paths on a DAG, expected rolls and probabilities, state machines for trading, sum over subsets and the monotonic deque speed up. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['digit dp', 'dp on dag', 'critical path', 'topological order', 'expected value', 'probability dp', 'state machine dp', 'stock cooldown', 'sos dp', 'sum over subsets', 'submask enumeration', 'monotonic deque', 'sliding window dp', 'convex hull trick', 'knuth optimization', 'divide and conquer optimization', 'knight dialer', 'number of digit one'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('dynamic-programming-2', 'dynamic-programming-2', '🧬 Dynamic programming 2'),
    'next': ('game-theory', 'game-theory', '♟️ Game theory'),
})
