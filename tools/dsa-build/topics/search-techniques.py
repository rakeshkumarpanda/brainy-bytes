# Search techniques: binary search on the answer, lower and upper bounds, ternary search,
# exponential and interpolation search, meet in the middle and binary search on real numbers.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('ship', py=r'''
def days_needed(weights, cap):                  # load boxes in order, start a new day when the ship is full
    days, load = 1, 0
    for w in weights:
        if load + w > cap:
            days += 1
            load = 0
        load += w
    return days


def least_capacity(weights, days):
    lo, hi = max(weights), sum(weights)         # the answer must lie in this range
    while lo < hi:
        mid = (lo + hi) // 2
        need = days_needed(weights, mid)
        print(f"try capacity {mid}: needs {need} days")
        if need <= days:
            hi = mid                            # mid works, maybe something smaller works too
        else:
            lo = mid + 1                        # mid is too small
    return lo


boxes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
print("smallest capacity for 5 days:", least_capacity(boxes, 5))
''', js=r'''
function daysNeeded(weights, cap) {              // load boxes in order, start a new day when the ship is full
  let days = 1, load = 0;
  for (const w of weights) {
    if (load + w > cap) { days++; load = 0; }
    load += w;
  }
  return days;
}

function leastCapacity(weights, days) {
  let lo = Math.max(...weights), hi = weights.reduce((a, b) => a + b, 0);   // the answer lies in this range
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    const need = daysNeeded(weights, mid);
    console.log(`try capacity ${mid}: needs ${need} days`);
    if (need <= days) hi = mid;                    // mid works, maybe something smaller works too
    else lo = mid + 1;                             // mid is too small
  }
  return lo;
}

const boxes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
console.log("smallest capacity for 5 days:", leastCapacity(boxes, 5));
''', java=r'''
public class ShipCapacity {
    static int daysNeeded(int[] weights, int cap) {  // load boxes in order, start a new day when the ship is full
        int days = 1, load = 0;
        for (int w : weights) {
            if (load + w > cap) { days++; load = 0; }
            load += w;
        }
        return days;
    }

    static int leastCapacity(int[] weights, int days) {
        int lo = 0, hi = 0;
        for (int w : weights) { lo = Math.max(lo, w); hi += w; }   // the answer lies in this range
        while (lo < hi) {
            int mid = (lo + hi) / 2;
            int need = daysNeeded(weights, mid);
            System.out.println("try capacity " + mid + ": needs " + need + " days");
            if (need <= days) hi = mid;                // mid works, maybe something smaller works too
            else lo = mid + 1;                         // mid is too small
        }
        return lo;
    }

    public static void main(String[] args) {
        int[] boxes = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10};
        System.out.println("smallest capacity for 5 days: " + leastCapacity(boxes, 5));
    }
}
''', ts=r'''
function daysNeeded(weights: number[], cap: number): number {   // start a new day when the ship is full
  let days = 1, load = 0;
  for (const w of weights) {
    if (load + w > cap) { days++; load = 0; }
    load += w;
  }
  return days;
}

function leastCapacity(weights: number[], days: number): number {
  let lo = Math.max(...weights), hi = weights.reduce((a, b) => a + b, 0);   // the answer lies in this range
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    const need = daysNeeded(weights, mid);
    console.log(`try capacity ${mid}: needs ${need} days`);
    if (need <= days) hi = mid;                    // mid works, maybe something smaller works too
    else lo = mid + 1;                             // mid is too small
  }
  return lo;
}

const boxes: number[] = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
console.log("smallest capacity for 5 days:", leastCapacity(boxes, 5));
''')

t.code('bounds', py=r'''
def lower_bound(a, x):                          # first index whose value is >= x
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


def upper_bound(a, x):                          # first index whose value is > x
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] <= x:
            lo = mid + 1
        else:
            hi = mid
    return lo


a = [1, 2, 4, 4, 4, 7, 9]
for x in (4, 5, 10):
    lo, up = lower_bound(a, x), upper_bound(a, x)
    print(f"x = {x}: lower bound {lo}, upper bound {up}, count {up - lo}")
''', js=r'''
function lowerBound(a, x) {                      // first index whose value is >= x
  let lo = 0, hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (a[mid] < x) lo = mid + 1; else hi = mid;
  }
  return lo;
}

function upperBound(a, x) {                      // first index whose value is > x
  let lo = 0, hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (a[mid] <= x) lo = mid + 1; else hi = mid;
  }
  return lo;
}

const a = [1, 2, 4, 4, 4, 7, 9];
for (const x of [4, 5, 10]) {
  const lo = lowerBound(a, x), up = upperBound(a, x);
  console.log(`x = ${x}: lower bound ${lo}, upper bound ${up}, count ${up - lo}`);
}
''', java=r'''
public class Bounds {
    static int lowerBound(int[] a, int x) {          // first index whose value is >= x
        int lo = 0, hi = a.length;
        while (lo < hi) {
            int mid = (lo + hi) >>> 1;
            if (a[mid] < x) lo = mid + 1; else hi = mid;
        }
        return lo;
    }

    static int upperBound(int[] a, int x) {          // first index whose value is > x
        int lo = 0, hi = a.length;
        while (lo < hi) {
            int mid = (lo + hi) >>> 1;
            if (a[mid] <= x) lo = mid + 1; else hi = mid;
        }
        return lo;
    }

    public static void main(String[] args) {
        int[] a = {1, 2, 4, 4, 4, 7, 9};
        for (int x : new int[]{4, 5, 10}) {
            int lo = lowerBound(a, x), up = upperBound(a, x);
            System.out.println("x = " + x + ": lower bound " + lo + ", upper bound " + up + ", count " + (up - lo));
        }
    }
}
''', ts=r'''
function lowerBound(a: number[], x: number): number {   // first index whose value is >= x
  let lo = 0, hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (a[mid] < x) lo = mid + 1; else hi = mid;
  }
  return lo;
}

function upperBound(a: number[], x: number): number {   // first index whose value is > x
  let lo = 0, hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (a[mid] <= x) lo = mid + 1; else hi = mid;
  }
  return lo;
}

const a: number[] = [1, 2, 4, 4, 4, 7, 9];
for (const x of [4, 5, 10]) {
  const lo = lowerBound(a, x), up = upperBound(a, x);
  console.log(`x = ${x}: lower bound ${lo}, upper bound ${up}, count ${up - lo}`);
}
''')

t.code('ternary', py=r'''
def f(x):                                       # a hill: goes up until x = 7, then goes down
    return 50 - (x - 7) * (x - 7)


lo, hi = 0, 20
while hi - lo > 2:
    m1 = lo + (hi - lo) // 3
    m2 = hi - (hi - lo) // 3
    if f(m1) < f(m2):
        lo = m1 + 1                             # the top is to the right of m1
    else:
        hi = m2 - 1                             # the top is to the left of m2
    print(f"m1 = {m1}, m2 = {m2}  ->  keep {lo}..{hi}")
best = lo
for x in range(lo, hi + 1):                     # at most 3 values are left, check them all
    if f(x) > f(best):
        best = x
print(f"top of the hill: x = {best}, f(x) = {f(best)}")
''', js=r'''
const f = x => 50 - (x - 7) * (x - 7);          // a hill: goes up until x = 7, then goes down

let lo = 0, hi = 20;
while (hi - lo > 2) {
  const m1 = lo + Math.floor((hi - lo) / 3);
  const m2 = hi - Math.floor((hi - lo) / 3);
  if (f(m1) < f(m2)) lo = m1 + 1;               // the top is to the right of m1
  else hi = m2 - 1;                             // the top is to the left of m2
  console.log(`m1 = ${m1}, m2 = ${m2}  ->  keep ${lo}..${hi}`);
}
let best = lo;
for (let x = lo; x <= hi; x++) if (f(x) > f(best)) best = x;   // at most 3 values are left
console.log(`top of the hill: x = ${best}, f(x) = ${f(best)}`);
''', java=r'''
public class TernarySearch {
    static int f(int x) { return 50 - (x - 7) * (x - 7); }   // a hill: up until x = 7, then down

    public static void main(String[] args) {
        int lo = 0, hi = 20;
        while (hi - lo > 2) {
            int m1 = lo + (hi - lo) / 3;
            int m2 = hi - (hi - lo) / 3;
            if (f(m1) < f(m2)) lo = m1 + 1;           // the top is to the right of m1
            else hi = m2 - 1;                         // the top is to the left of m2
            System.out.println("m1 = " + m1 + ", m2 = " + m2 + "  ->  keep " + lo + ".." + hi);
        }
        int best = lo;
        for (int x = lo; x <= hi; x++) if (f(x) > f(best)) best = x;   // at most 3 values are left
        System.out.println("top of the hill: x = " + best + ", f(x) = " + f(best));
    }
}
''', ts=r'''
const f = (x: number): number => 50 - (x - 7) * (x - 7);   // a hill: up until x = 7, then down

let lo = 0, hi = 20;
while (hi - lo > 2) {
  const m1 = lo + Math.floor((hi - lo) / 3);
  const m2 = hi - Math.floor((hi - lo) / 3);
  if (f(m1) < f(m2)) lo = m1 + 1;               // the top is to the right of m1
  else hi = m2 - 1;                             // the top is to the left of m2
  console.log(`m1 = ${m1}, m2 = ${m2}  ->  keep ${lo}..${hi}`);
}
let best = lo;
for (let x = lo; x <= hi; x++) if (f(x) > f(best)) best = x;   // at most 3 values are left
console.log(`top of the hill: x = ${best}, f(x) = ${f(best)}`);
''')

t.code('expo', py=r'''
def binary(a, x, lo, hi):
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == x:
            return mid
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def exponential(a, x):
    if a[0] == x:
        return 0
    b = 1
    while b < len(a) and a[b] < x:              # double the bound until it passes x
        print(f"  a[{b}] = {a[b]} is smaller, double the bound")
        b *= 2
    return binary(a, x, b // 2, min(b, len(a) - 1))


def interpolation(a, x):
    lo, hi, probes = 0, len(a) - 1, 0
    while lo <= hi and a[lo] <= x <= a[hi]:
        probes += 1
        pos = lo if a[hi] == a[lo] else lo + (x - a[lo]) * (hi - lo) // (a[hi] - a[lo])
        if a[pos] == x:
            return pos, probes
        if a[pos] < x:
            lo = pos + 1
        else:
            hi = pos - 1
    return -1, probes


a = [2, 5, 8, 12, 16, 23, 38, 56, 72, 91, 105, 120, 133, 150, 168, 190]
print("exponential search for 133:")
print("  found at index", exponential(a, 133))
even = [10 * (i + 1) for i in range(16)]
idx, probes = interpolation(even, 130)
print(f"interpolation search for 130: index {idx} after {probes} probe")
''', js=r'''
function binary(a, x, lo, hi) {
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (a[mid] === x) return mid;
    if (a[mid] < x) lo = mid + 1; else hi = mid - 1;
  }
  return -1;
}

function exponential(a, x) {
  if (a[0] === x) return 0;
  let b = 1;
  while (b < a.length && a[b] < x) {             // double the bound until it passes x
    console.log(`  a[${b}] = ${a[b]} is smaller, double the bound`);
    b *= 2;
  }
  return binary(a, x, b >> 1, Math.min(b, a.length - 1));
}

function interpolation(a, x) {
  let lo = 0, hi = a.length - 1, probes = 0;
  while (lo <= hi && a[lo] <= x && x <= a[hi]) {
    probes++;
    const pos = a[hi] === a[lo] ? lo : lo + Math.floor((x - a[lo]) * (hi - lo) / (a[hi] - a[lo]));
    if (a[pos] === x) return [pos, probes];
    if (a[pos] < x) lo = pos + 1; else hi = pos - 1;
  }
  return [-1, probes];
}

const a = [2, 5, 8, 12, 16, 23, 38, 56, 72, 91, 105, 120, 133, 150, 168, 190];
console.log("exponential search for 133:");
console.log("  found at index", exponential(a, 133));
const even = Array.from({ length: 16 }, (_, i) => 10 * (i + 1));
const [idx, probes] = interpolation(even, 130);
console.log(`interpolation search for 130: index ${idx} after ${probes} probe`);
''', java=r'''
public class ExpoSearch {
    static int binary(int[] a, int x, int lo, int hi) {
        while (lo <= hi) {
            int mid = (lo + hi) >>> 1;
            if (a[mid] == x) return mid;
            if (a[mid] < x) lo = mid + 1; else hi = mid - 1;
        }
        return -1;
    }

    static int exponential(int[] a, int x) {
        if (a[0] == x) return 0;
        int b = 1;
        while (b < a.length && a[b] < x) {             // double the bound until it passes x
            System.out.println("  a[" + b + "] = " + a[b] + " is smaller, double the bound");
            b *= 2;
        }
        return binary(a, x, b / 2, Math.min(b, a.length - 1));
    }

    static int probes = 0;

    static int interpolation(int[] a, int x) {
        int lo = 0, hi = a.length - 1;
        while (lo <= hi && a[lo] <= x && x <= a[hi]) {
            probes++;
            int pos = a[hi] == a[lo] ? lo : lo + (x - a[lo]) * (hi - lo) / (a[hi] - a[lo]);
            if (a[pos] == x) return pos;
            if (a[pos] < x) lo = pos + 1; else hi = pos - 1;
        }
        return -1;
    }

    public static void main(String[] args) {
        int[] a = {2, 5, 8, 12, 16, 23, 38, 56, 72, 91, 105, 120, 133, 150, 168, 190};
        System.out.println("exponential search for 133:");
        System.out.println("  found at index " + exponential(a, 133));
        int[] even = new int[16];
        for (int i = 0; i < 16; i++) even[i] = 10 * (i + 1);
        int idx = interpolation(even, 130);
        System.out.println("interpolation search for 130: index " + idx + " after " + probes + " probe");
    }
}
''', ts=r'''
function binary(a: number[], x: number, lo: number, hi: number): number {
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (a[mid] === x) return mid;
    if (a[mid] < x) lo = mid + 1; else hi = mid - 1;
  }
  return -1;
}

function exponential(a: number[], x: number): number {
  if (a[0] === x) return 0;
  let b = 1;
  while (b < a.length && a[b] < x) {             // double the bound until it passes x
    console.log(`  a[${b}] = ${a[b]} is smaller, double the bound`);
    b *= 2;
  }
  return binary(a, x, b >> 1, Math.min(b, a.length - 1));
}

function interpolation(a: number[], x: number): [number, number] {
  let lo = 0, hi = a.length - 1, probes = 0;
  while (lo <= hi && a[lo] <= x && x <= a[hi]) {
    probes++;
    const pos = a[hi] === a[lo] ? lo : lo + Math.floor((x - a[lo]) * (hi - lo) / (a[hi] - a[lo]));
    if (a[pos] === x) return [pos, probes];
    if (a[pos] < x) lo = pos + 1; else hi = pos - 1;
  }
  return [-1, probes];
}

const a: number[] = [2, 5, 8, 12, 16, 23, 38, 56, 72, 91, 105, 120, 133, 150, 168, 190];
console.log("exponential search for 133:");
console.log("  found at index", exponential(a, 133));
const even: number[] = Array.from({ length: 16 }, (_, i) => 10 * (i + 1));
const [idx, probes] = interpolation(even, 130);
console.log(`interpolation search for 130: index ${idx} after ${probes} probe`);
''')

t.code('mitm', py=r'''
def subset_sums(nums):                          # every possible sum of a small list, 2^n of them
    sums = [0]
    for x in nums:
        sums = sums + [s + x for s in sums]
    return sums


def count_equal(a, x):                          # how many times x appears in the sorted list a
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    first = lo
    hi = len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] <= x:
            lo = mid + 1
        else:
            hi = mid
    return lo - first


nums, target = [3, 34, 4, 12, 5, 2], 9
left = subset_sums(nums[:3])
right = sorted(subset_sums(nums[3:]))
print("left sums: ", left)
print("right sums:", right)
ways = 0
for s in left:
    ways += count_equal(right, target - s)      # the right half must supply the rest
print("subsets that add up to", target, "=", ways)
''', js=r'''
function subsetSums(nums) {                      // every possible sum of a small list, 2^n of them
  let sums = [0];
  for (const x of nums) sums = sums.concat(sums.map(s => s + x));
  return sums;
}

function countEqual(a, x) {                      // how many times x appears in the sorted list a
  let lo = 0, hi = a.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (a[mid] < x) lo = mid + 1; else hi = mid; }
  const first = lo;
  hi = a.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (a[mid] <= x) lo = mid + 1; else hi = mid; }
  return lo - first;
}

const nums = [3, 34, 4, 12, 5, 2], target = 9;
const left = subsetSums(nums.slice(0, 3));
const right = subsetSums(nums.slice(3)).sort((p, q) => p - q);
console.log("left sums: ", `[${left.join(", ")}]`);
console.log("right sums:", `[${right.join(", ")}]`);
let ways = 0;
for (const s of left) ways += countEqual(right, target - s);   // the right half must supply the rest
console.log("subsets that add up to", target, "=", ways);
''', java=r'''
import java.util.*;

public class MeetMiddle {
    static List<Integer> subsetSums(int[] nums, int from, int to) {   // every sum, 2^n of them
        List<Integer> sums = new ArrayList<>(List.of(0));
        for (int i = from; i < to; i++) {
            int size = sums.size();
            for (int k = 0; k < size; k++) sums.add(sums.get(k) + nums[i]);
        }
        return sums;
    }

    static int countEqual(List<Integer> a, int x) {   // how many times x appears in the sorted list a
        int lo = 0, hi = a.size();
        while (lo < hi) { int mid = (lo + hi) >>> 1; if (a.get(mid) < x) lo = mid + 1; else hi = mid; }
        int first = lo;
        hi = a.size();
        while (lo < hi) { int mid = (lo + hi) >>> 1; if (a.get(mid) <= x) lo = mid + 1; else hi = mid; }
        return lo - first;
    }

    public static void main(String[] args) {
        int[] nums = {3, 34, 4, 12, 5, 2};
        int target = 9;
        List<Integer> left = subsetSums(nums, 0, 3);
        List<Integer> right = subsetSums(nums, 3, 6);
        Collections.sort(right);
        System.out.println("left sums:  " + left);
        System.out.println("right sums: " + right);
        int ways = 0;
        for (int s : left) ways += countEqual(right, target - s);   // the right half supplies the rest
        System.out.println("subsets that add up to " + target + " = " + ways);
    }
}
''', ts=r'''
function subsetSums(nums: number[]): number[] {   // every possible sum of a small list, 2^n of them
  let sums: number[] = [0];
  for (const x of nums) sums = sums.concat(sums.map(s => s + x));
  return sums;
}

function countEqual(a: number[], x: number): number {   // how many times x appears in sorted a
  let lo = 0, hi = a.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (a[mid] < x) lo = mid + 1; else hi = mid; }
  const first = lo;
  hi = a.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (a[mid] <= x) lo = mid + 1; else hi = mid; }
  return lo - first;
}

const nums: number[] = [3, 34, 4, 12, 5, 2], target = 9;
const left = subsetSums(nums.slice(0, 3));
const right = subsetSums(nums.slice(3)).sort((p, q) => p - q);
console.log("left sums: ", `[${left.join(", ")}]`);
console.log("right sums:", `[${right.join(", ")}]`);
let ways = 0;
for (const s of left) ways += countEqual(right, target - s);   // the right half must supply the rest
console.log("subsets that add up to", target, "=", ways);
''')

t.code('realbs', py=r'''
def root(n, power):                             # the number r with r ** power == n, for n >= 1
    lo, hi = 0.0, float(n)
    for _ in range(60):                         # every round halves the gap, 60 rounds is plenty
        mid = (lo + hi) / 2
        if mid ** power < n:
            lo = mid
        else:
            hi = mid
    return hi


print(f"square root of 2 = {root(2, 2):.6f}")
print(f"cube root of 27  = {root(27, 3):.6f}")
gap, rounds = 2.0, 0
while gap > 0.000001:                           # how many halvings shrink a gap of 2 below one millionth
    gap /= 2
    rounds += 1
print("rounds needed for 6 decimals:", rounds)
''', js=r'''
function root(n, power) {                        // the number r with r ** power == n, for n >= 1
  let lo = 0, hi = n;
  for (let i = 0; i < 60; i++) {                 // every round halves the gap, 60 rounds is plenty
    const mid = (lo + hi) / 2;
    if (mid ** power < n) lo = mid; else hi = mid;
  }
  return hi;
}

console.log(`square root of 2 = ${root(2, 2).toFixed(6)}`);
console.log(`cube root of 27  = ${root(27, 3).toFixed(6)}`);
let gap = 2, rounds = 0;
while (gap > 0.000001) { gap /= 2; rounds++; }   // halvings that shrink a gap of 2 below one millionth
console.log("rounds needed for 6 decimals:", rounds);
''', java=r'''
public class RealBinarySearch {
    static double root(double n, int power) {        // the number r with r ^ power == n, for n >= 1
        double lo = 0, hi = n;
        for (int i = 0; i < 60; i++) {               // every round halves the gap, 60 rounds is plenty
            double mid = (lo + hi) / 2;
            if (Math.pow(mid, power) < n) lo = mid; else hi = mid;
        }
        return hi;
    }

    public static void main(String[] args) {
        System.out.println("square root of 2 = " + String.format("%.6f", root(2, 2)));
        System.out.println("cube root of 27  = " + String.format("%.6f", root(27, 3)));
        double gap = 2;
        int rounds = 0;
        while (gap > 0.000001) { gap /= 2; rounds++; }   // halvings that shrink a gap of 2 below 1e-6
        System.out.println("rounds needed for 6 decimals: " + rounds);
    }
}
''', ts=r'''
function root(n: number, power: number): number {   // the number r with r ** power == n, for n >= 1
  let lo = 0, hi = n;
  for (let i = 0; i < 60; i++) {                 // every round halves the gap, 60 rounds is plenty
    const mid = (lo + hi) / 2;
    if (mid ** power < n) lo = mid; else hi = mid;
  }
  return hi;
}

console.log(`square root of 2 = ${root(2, 2).toFixed(6)}`);
console.log(`cube root of 27  = ${root(27, 3).toFixed(6)}`);
let gap = 2, rounds = 0;
while (gap > 0.000001) { gap /= 2; rounds++; }   // halvings that shrink a gap of 2 below one millionth
console.log("rounds needed for 6 decimals:", rounds);
''')

# ---------------------------------------------------------------- LeetCode programs
t.code('p_guess', py=r'''
def make_game(pick):
    def guess(num):                             # the judge: -1 if num is too big, 1 if too small, 0 if right
        return -1 if num > pick else (1 if num < pick else 0)
    return guess


def guess_number(n, guess):
    lo, hi, tries = 1, n, 0
    while True:
        mid = (lo + hi) // 2
        tries += 1
        g = guess(mid)
        if g == 0:
            return mid, tries
        if g < 0:
            hi = mid - 1
        else:
            lo = mid + 1


for n, pick in ((10, 6), (1, 1), (2, 1), (100, 73)):
    num, tries = guess_number(n, make_game(pick))
    print(f"n = {n}: the number is {num}, found after {tries} guess{'' if tries == 1 else 'es'}")
''', js=r'''
function makeGame(pick) {                        // the judge: -1 if too big, 1 if too small, 0 if right
  return num => (num > pick ? -1 : num < pick ? 1 : 0);
}

function guessNumber(n, guess) {
  let lo = 1, hi = n, tries = 0;
  while (true) {
    const mid = Math.floor((lo + hi) / 2);
    tries++;
    const g = guess(mid);
    if (g === 0) return [mid, tries];
    if (g < 0) hi = mid - 1; else lo = mid + 1;
  }
}

for (const [n, pick] of [[10, 6], [1, 1], [2, 1], [100, 73]]) {
  const [num, tries] = guessNumber(n, makeGame(pick));
  console.log(`n = ${n}: the number is ${num}, found after ${tries} guess${tries === 1 ? "" : "es"}`);
}
''', java=r'''
public class GuessNumber {
    static int pick, tries;

    static int guess(int num) { return num > pick ? -1 : (num < pick ? 1 : 0); }   // the judge

    static int guessNumber(int n) {
        int lo = 1, hi = n;
        tries = 0;
        while (true) {
            int mid = lo + (hi - lo) / 2;              // no overflow even when n is huge
            tries++;
            int g = guess(mid);
            if (g == 0) return mid;
            if (g < 0) hi = mid - 1; else lo = mid + 1;
        }
    }

    public static void main(String[] args) {
        int[][] games = {{10, 6}, {1, 1}, {2, 1}, {100, 73}};
        for (int[] g : games) {
            pick = g[1];
            int num = guessNumber(g[0]);
            System.out.println("n = " + g[0] + ": the number is " + num + ", found after " + tries + " guess" + (tries == 1 ? "" : "es"));
        }
    }
}
''', ts=r'''
function makeGame(pick: number): (num: number) => number {   // -1 if too big, 1 if too small, 0 if right
  return (num: number) => (num > pick ? -1 : num < pick ? 1 : 0);
}

function guessNumber(n: number, guess: (num: number) => number): [number, number] {
  let lo = 1, hi = n, tries = 0;
  while (true) {
    const mid = Math.floor((lo + hi) / 2);
    tries++;
    const g = guess(mid);
    if (g === 0) return [mid, tries];
    if (g < 0) hi = mid - 1; else lo = mid + 1;
  }
}

for (const [n, pick] of [[10, 6], [1, 1], [2, 1], [100, 73]]) {
  const [num, tries] = guessNumber(n, makeGame(pick));
  console.log(`n = ${n}: the number is ${num}, found after ${tries} guess${tries === 1 ? "" : "es"}`);
}
''')

t.code('p_badver', py=r'''
def first_bad_version(n, is_bad):
    lo, hi = 1, n
    while lo < hi:                              # find the first version where is_bad turns true
        mid = (lo + hi) // 2
        if is_bad(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


for n, bad in ((5, 4), (1, 1), (20, 13)):
    calls = []
    def is_bad(v, bad=bad):
        calls.append(v)
        return v >= bad
    print(f"n = {n}: first bad version {first_bad_version(n, is_bad)}, checked {calls}")
''', js=r'''
function firstBadVersion(n, isBad) {
  let lo = 1, hi = n;
  while (lo < hi) {                              // find the first version where isBad turns true
    const mid = Math.floor((lo + hi) / 2);
    if (isBad(mid)) hi = mid; else lo = mid + 1;
  }
  return lo;
}

for (const [n, bad] of [[5, 4], [1, 1], [20, 13]]) {
  const calls = [];
  const isBad = v => { calls.push(v); return v >= bad; };
  const ans = firstBadVersion(n, isBad);
  console.log(`n = ${n}: first bad version ${ans}, checked [${calls.join(", ")}]`);
}
''', java=r'''
import java.util.*;

public class FirstBadVersion {
    static int bad;
    static List<Integer> calls = new ArrayList<>();

    static boolean isBadVersion(int v) { calls.add(v); return v >= bad; }

    static int firstBadVersion(int n) {
        int lo = 1, hi = n;
        while (lo < hi) {                              // find the first version where it turns bad
            int mid = lo + (hi - lo) / 2;
            if (isBadVersion(mid)) hi = mid; else lo = mid + 1;
        }
        return lo;
    }

    public static void main(String[] args) {
        int[][] cases = {{5, 4}, {1, 1}, {20, 13}};
        for (int[] c : cases) {
            bad = c[1];
            calls.clear();
            int ans = firstBadVersion(c[0]);
            System.out.println("n = " + c[0] + ": first bad version " + ans + ", checked " + calls);
        }
    }
}
''', ts=r'''
function firstBadVersion(n: number, isBad: (v: number) => boolean): number {
  let lo = 1, hi = n;
  while (lo < hi) {                              // find the first version where isBad turns true
    const mid = Math.floor((lo + hi) / 2);
    if (isBad(mid)) hi = mid; else lo = mid + 1;
  }
  return lo;
}

for (const [n, bad] of [[5, 4], [1, 1], [20, 13]]) {
  const calls: number[] = [];
  const isBad = (v: number): boolean => { calls.push(v); return v >= bad; };
  const ans = firstBadVersion(n, isBad);
  console.log(`n = ${n}: first bad version ${ans}, checked [${calls.join(", ")}]`);
}
''')

t.code('p_koko', py=r'''
def hours(piles, k):                            # each pile takes ceil(pile / k) hours
    return sum((p + k - 1) // k for p in piles)


def min_eating_speed(piles, h):
    lo, hi = 1, max(piles)
    while lo < hi:
        mid = (lo + hi) // 2
        if hours(piles, mid) <= h:
            hi = mid                            # fast enough, try slower
        else:
            lo = mid + 1
    return lo


print(min_eating_speed([3, 6, 7, 11], 8))
print(min_eating_speed([30, 11, 23, 4, 20], 5))
print(min_eating_speed([30, 11, 23, 4, 20], 6))
''', js=r'''
const hours = (piles, k) => piles.reduce((s, p) => s + Math.ceil(p / k), 0);   // ceil(pile / k) each

function minEatingSpeed(piles, h) {
  let lo = 1, hi = Math.max(...piles);
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (hours(piles, mid) <= h) hi = mid;        // fast enough, try slower
    else lo = mid + 1;
  }
  return lo;
}

console.log(minEatingSpeed([3, 6, 7, 11], 8));
console.log(minEatingSpeed([30, 11, 23, 4, 20], 5));
console.log(minEatingSpeed([30, 11, 23, 4, 20], 6));
''', java=r'''
public class KokoBananas {
    static long hours(int[] piles, int k) {           // each pile takes ceil(pile / k) hours
        long h = 0;
        for (int p : piles) h += (p + k - 1) / k;
        return h;
    }

    static int minEatingSpeed(int[] piles, int h) {
        int lo = 1, hi = 0;
        for (int p : piles) hi = Math.max(hi, p);
        while (lo < hi) {
            int mid = lo + (hi - lo) / 2;
            if (hours(piles, mid) <= h) hi = mid;      // fast enough, try slower
            else lo = mid + 1;
        }
        return lo;
    }

    public static void main(String[] args) {
        System.out.println(minEatingSpeed(new int[]{3, 6, 7, 11}, 8));
        System.out.println(minEatingSpeed(new int[]{30, 11, 23, 4, 20}, 5));
        System.out.println(minEatingSpeed(new int[]{30, 11, 23, 4, 20}, 6));
    }
}
''', ts=r'''
const hours = (piles: number[], k: number): number => piles.reduce((s, p) => s + Math.ceil(p / k), 0);

function minEatingSpeed(piles: number[], h: number): number {
  let lo = 1, hi = Math.max(...piles);
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (hours(piles, mid) <= h) hi = mid;        // fast enough, try slower
    else lo = mid + 1;
  }
  return lo;
}

console.log(minEatingSpeed([3, 6, 7, 11], 8));
console.log(minEatingSpeed([30, 11, 23, 4, 20], 5));
console.log(minEatingSpeed([30, 11, 23, 4, 20], 6));
''')

t.code('p_peak', py=r'''
def find_peak(nums):
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < nums[mid + 1]:
            lo = mid + 1                        # the slope goes up, a peak lies to the right
        else:
            hi = mid                            # the slope goes down, a peak is here or to the left
    return lo


print(find_peak([1, 2, 3, 1]))
print(find_peak([1, 2, 1, 3, 5, 6, 4]))
print(find_peak([5]))
''', js=r'''
function findPeak(nums) {
  let lo = 0, hi = nums.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (nums[mid] < nums[mid + 1]) lo = mid + 1;   // the slope goes up, a peak lies to the right
    else hi = mid;                                 // the slope goes down, a peak is here or left
  }
  return lo;
}

console.log(findPeak([1, 2, 3, 1]));
console.log(findPeak([1, 2, 1, 3, 5, 6, 4]));
console.log(findPeak([5]));
''', java=r'''
public class FindPeak {
    static int findPeak(int[] nums) {
        int lo = 0, hi = nums.length - 1;
        while (lo < hi) {
            int mid = (lo + hi) >>> 1;
            if (nums[mid] < nums[mid + 1]) lo = mid + 1;   // the slope goes up, a peak lies right
            else hi = mid;                                 // the slope goes down, peak here or left
        }
        return lo;
    }

    public static void main(String[] args) {
        System.out.println(findPeak(new int[]{1, 2, 3, 1}));
        System.out.println(findPeak(new int[]{1, 2, 1, 3, 5, 6, 4}));
        System.out.println(findPeak(new int[]{5}));
    }
}
''', ts=r'''
function findPeak(nums: number[]): number {
  let lo = 0, hi = nums.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (nums[mid] < nums[mid + 1]) lo = mid + 1;   // the slope goes up, a peak lies to the right
    else hi = mid;                                 // the slope goes down, a peak is here or left
  }
  return lo;
}

console.log(findPeak([1, 2, 3, 1]));
console.log(findPeak([1, 2, 1, 3, 5, 6, 4]));
console.log(findPeak([5]));
''')

t.code('p_split', py=r'''
def pieces(nums, limit):                        # how many pieces if no piece may go over limit
    count, total = 1, 0
    for x in nums:
        if total + x > limit:
            count += 1
            total = 0
        total += x
    return count


def split_array(nums, k):
    lo, hi = max(nums), sum(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if pieces(nums, mid) <= k:
            hi = mid
        else:
            lo = mid + 1
    return lo


print(split_array([7, 2, 5, 10, 8], 2))
print(split_array([1, 2, 3, 4, 5], 2))
print(split_array([1, 4, 4], 3))
''', js=r'''
function pieces(nums, limit) {                   // how many pieces if no piece may go over limit
  let count = 1, total = 0;
  for (const x of nums) {
    if (total + x > limit) { count++; total = 0; }
    total += x;
  }
  return count;
}

function splitArray(nums, k) {
  let lo = Math.max(...nums), hi = nums.reduce((a, b) => a + b, 0);
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (pieces(nums, mid) <= k) hi = mid; else lo = mid + 1;
  }
  return lo;
}

console.log(splitArray([7, 2, 5, 10, 8], 2));
console.log(splitArray([1, 2, 3, 4, 5], 2));
console.log(splitArray([1, 4, 4], 3));
''', java=r'''
public class SplitArray {
    static int pieces(int[] nums, long limit) {        // how many pieces if none may go over limit
        int count = 1;
        long total = 0;
        for (int x : nums) {
            if (total + x > limit) { count++; total = 0; }
            total += x;
        }
        return count;
    }

    static long splitArray(int[] nums, int k) {
        long lo = 0, hi = 0;
        for (int x : nums) { lo = Math.max(lo, x); hi += x; }
        while (lo < hi) {
            long mid = (lo + hi) / 2;
            if (pieces(nums, mid) <= k) hi = mid; else lo = mid + 1;
        }
        return lo;
    }

    public static void main(String[] args) {
        System.out.println(splitArray(new int[]{7, 2, 5, 10, 8}, 2));
        System.out.println(splitArray(new int[]{1, 2, 3, 4, 5}, 2));
        System.out.println(splitArray(new int[]{1, 4, 4}, 3));
    }
}
''', ts=r'''
function pieces(nums: number[], limit: number): number {   // pieces if none may go over limit
  let count = 1, total = 0;
  for (const x of nums) {
    if (total + x > limit) { count++; total = 0; }
    total += x;
  }
  return count;
}

function splitArray(nums: number[], k: number): number {
  let lo = Math.max(...nums), hi = nums.reduce((a, b) => a + b, 0);
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (pieces(nums, mid) <= k) hi = mid; else lo = mid + 1;
  }
  return lo;
}

console.log(splitArray([7, 2, 5, 10, 8], 2));
console.log(splitArray([1, 2, 3, 4, 5], 2));
console.log(splitArray([1, 4, 4], 3));
''')

t.code('p_trips', py=r'''
def minimum_time(time, total_trips):
    lo, hi = 1, min(time) * total_trips         # the fastest bus alone could do every trip by then
    while lo < hi:
        mid = (lo + hi) // 2
        trips = sum(mid // t for t in time)     # trips finished by time mid
        if trips >= total_trips:
            hi = mid
        else:
            lo = mid + 1
    return lo


print(minimum_time([1, 2, 3], 5))
print(minimum_time([2], 1))
print(minimum_time([5, 10, 10], 9))
''', js=r'''
function minimumTime(time, totalTrips) {
  let lo = 1, hi = Math.min(...time) * totalTrips;   // the fastest bus alone could do every trip
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    const trips = time.reduce((s, t) => s + Math.floor(mid / t), 0);   // trips finished by time mid
    if (trips >= totalTrips) hi = mid; else lo = mid + 1;
  }
  return lo;
}

console.log(minimumTime([1, 2, 3], 5));
console.log(minimumTime([2], 1));
console.log(minimumTime([5, 10, 10], 9));
''', java=r'''
public class MinimumTimeTrips {
    static long minimumTime(int[] time, int totalTrips) {
        int fastest = Integer.MAX_VALUE;
        for (int t : time) fastest = Math.min(fastest, t);
        long lo = 1, hi = (long) fastest * totalTrips;     // the fastest bus alone could do every trip
        while (lo < hi) {
            long mid = (lo + hi) / 2, trips = 0;
            for (int t : time) trips += mid / t;           // trips finished by time mid
            if (trips >= totalTrips) hi = mid; else lo = mid + 1;
        }
        return lo;
    }

    public static void main(String[] args) {
        System.out.println(minimumTime(new int[]{1, 2, 3}, 5));
        System.out.println(minimumTime(new int[]{2}, 1));
        System.out.println(minimumTime(new int[]{5, 10, 10}, 9));
    }
}
''', ts=r'''
function minimumTime(time: number[], totalTrips: number): number {
  let lo = 1, hi = Math.min(...time) * totalTrips;   // the fastest bus alone could do every trip
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    const trips = time.reduce((s, t) => s + Math.floor(mid / t), 0);   // trips finished by time mid
    if (trips >= totalTrips) hi = mid; else lo = mid + 1;
  }
  return lo;
}

console.log(minimumTime([1, 2, 3], 5));
console.log(minimumTime([2], 1));
console.log(minimumTime([5, 10, 10], 9));
''')

t.code('p_closest', py=r'''
def all_sums(nums):
    sums = [0]
    for x in nums:
        sums = sums + [s + x for s in sums]
    return sums


def min_abs_difference(nums, goal):
    half = len(nums) // 2
    left = sorted(all_sums(nums[:half]))
    right = sorted(all_sums(nums[half:]))
    i, j, best = 0, len(right) - 1, abs(goal)  # the empty subsequence gives |goal|
    while i < len(left) and j >= 0:            # left goes up, right comes down
        s = left[i] + right[j]
        best = min(best, abs(s - goal))
        if s < goal:
            i += 1
        elif s > goal:
            j -= 1
        else:
            return 0
    return best


print(min_abs_difference([5, -7, 3, 5], 6))
print(min_abs_difference([7, -9, 15, -2], -5))
print(min_abs_difference([1, 2, 3], -7))
''', js=r'''
function allSums(nums) {
  let sums = [0];
  for (const x of nums) sums = sums.concat(sums.map(s => s + x));
  return sums;
}

function minAbsDifference(nums, goal) {
  const half = nums.length >> 1;
  const left = allSums(nums.slice(0, half)).sort((a, b) => a - b);
  const right = allSums(nums.slice(half)).sort((a, b) => a - b);
  let i = 0, j = right.length - 1, best = Math.abs(goal);   // the empty subsequence gives |goal|
  while (i < left.length && j >= 0) {                         // left goes up, right comes down
    const s = left[i] + right[j];
    best = Math.min(best, Math.abs(s - goal));
    if (s < goal) i++;
    else if (s > goal) j--;
    else return 0;
  }
  return best;
}

console.log(minAbsDifference([5, -7, 3, 5], 6));
console.log(minAbsDifference([7, -9, 15, -2], -5));
console.log(minAbsDifference([1, 2, 3], -7));
''', java=r'''
import java.util.*;

public class ClosestSubsequenceSum {
    static int[] allSums(int[] nums, int from, int to) {
        int[] sums = new int[1 << (to - from)];
        int size = 1;
        for (int i = from; i < to; i++) {
            for (int k = 0; k < size; k++) sums[size + k] = sums[k] + nums[i];
            size *= 2;
        }
        Arrays.sort(sums);
        return sums;
    }

    static int minAbsDifference(int[] nums, int goal) {
        int half = nums.length / 2;
        int[] left = allSums(nums, 0, half), right = allSums(nums, half, nums.length);
        int i = 0, j = right.length - 1, best = Math.abs(goal);   // the empty subsequence gives |goal|
        while (i < left.length && j >= 0) {                       // left goes up, right comes down
            int s = left[i] + right[j];
            best = Math.min(best, Math.abs(s - goal));
            if (s < goal) i++;
            else if (s > goal) j--;
            else return 0;
        }
        return best;
    }

    public static void main(String[] args) {
        System.out.println(minAbsDifference(new int[]{5, -7, 3, 5}, 6));
        System.out.println(minAbsDifference(new int[]{7, -9, 15, -2}, -5));
        System.out.println(minAbsDifference(new int[]{1, 2, 3}, -7));
    }
}
''', ts=r'''
function allSums(nums: number[]): number[] {
  let sums: number[] = [0];
  for (const x of nums) sums = sums.concat(sums.map(s => s + x));
  return sums;
}

function minAbsDifference(nums: number[], goal: number): number {
  const half = nums.length >> 1;
  const left = allSums(nums.slice(0, half)).sort((a, b) => a - b);
  const right = allSums(nums.slice(half)).sort((a, b) => a - b);
  let i = 0, j = right.length - 1, best = Math.abs(goal);   // the empty subsequence gives |goal|
  while (i < left.length && j >= 0) {                         // left goes up, right comes down
    const s = left[i] + right[j];
    best = Math.min(best, Math.abs(s - goal));
    if (s < goal) i++;
    else if (s > goal) j--;
    else return 0;
  }
  return best;
}

console.log(minAbsDifference([5, -7, 3, 5], 6));
console.log(minAbsDifference([7, -9, 15, -2], -5));
console.log(minAbsDifference([1, 2, 3], -7));
''')

t.code('p_kdist', py=r'''
def pairs_within(nums, d):                      # pairs whose distance is at most d, by two pointers
    count, left = 0, 0
    for right in range(len(nums)):
        while nums[right] - nums[left] > d:
            left += 1
        count += right - left
    return count


def smallest_distance_pair(nums, k):
    nums = sorted(nums)
    lo, hi = 0, nums[-1] - nums[0]
    while lo < hi:
        mid = (lo + hi) // 2
        if pairs_within(nums, mid) >= k:
            hi = mid
        else:
            lo = mid + 1
    return lo


print(smallest_distance_pair([1, 3, 1], 1))
print(smallest_distance_pair([1, 1, 1], 2))
print(smallest_distance_pair([1, 6, 1], 3))
''', js=r'''
function pairsWithin(nums, d) {                  // pairs whose distance is at most d, by two pointers
  let count = 0, left = 0;
  for (let right = 0; right < nums.length; right++) {
    while (nums[right] - nums[left] > d) left++;
    count += right - left;
  }
  return count;
}

function smallestDistancePair(nums, k) {
  nums = nums.slice().sort((a, b) => a - b);
  let lo = 0, hi = nums[nums.length - 1] - nums[0];
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (pairsWithin(nums, mid) >= k) hi = mid; else lo = mid + 1;
  }
  return lo;
}

console.log(smallestDistancePair([1, 3, 1], 1));
console.log(smallestDistancePair([1, 1, 1], 2));
console.log(smallestDistancePair([1, 6, 1], 3));
''', java=r'''
import java.util.*;

public class KthPairDistance {
    static int pairsWithin(int[] nums, int d) {         // pairs whose distance is at most d
        int count = 0, left = 0;
        for (int right = 0; right < nums.length; right++) {
            while (nums[right] - nums[left] > d) left++;
            count += right - left;
        }
        return count;
    }

    static int smallestDistancePair(int[] nums, int k) {
        Arrays.sort(nums);
        int lo = 0, hi = nums[nums.length - 1] - nums[0];
        while (lo < hi) {
            int mid = (lo + hi) >>> 1;
            if (pairsWithin(nums, mid) >= k) hi = mid; else lo = mid + 1;
        }
        return lo;
    }

    public static void main(String[] args) {
        System.out.println(smallestDistancePair(new int[]{1, 3, 1}, 1));
        System.out.println(smallestDistancePair(new int[]{1, 1, 1}, 2));
        System.out.println(smallestDistancePair(new int[]{1, 6, 1}, 3));
    }
}
''', ts=r'''
function pairsWithin(nums: number[], d: number): number {   // pairs at distance at most d
  let count = 0, left = 0;
  for (let right = 0; right < nums.length; right++) {
    while (nums[right] - nums[left] > d) left++;
    count += right - left;
  }
  return count;
}

function smallestDistancePair(input: number[], k: number): number {
  const nums = input.slice().sort((a, b) => a - b);
  let lo = 0, hi = nums[nums.length - 1] - nums[0];
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (pairsWithin(nums, mid) >= k) hi = mid; else lo = mid + 1;
  }
  return lo;
}

console.log(smallestDistancePair([1, 3, 1], 1));
console.log(smallestDistancePair([1, 1, 1], 2));
console.log(smallestDistancePair([1, 6, 1], 3));
''')

# ---------------------------------------------------------------- practice
t.leet(278, 'e', 'p_badver', title='First Bad Version', url='https://leetcode.com/problems/first-bad-version/', diff='Easy',
       statement='<p>Versions 1 to n of a product were released in order. From some version onward, every version is bad. You can call isBadVersion(v). Find the first bad version with as few calls as you can.</p>',
       example='n = 5, first bad = 4\nisBadVersion(3)  →  false\nisBadVersion(5)  →  true\nisBadVersion(4)  →  true\nanswer  →  4',
       hint='The answers look like false, false, false, true, true. Find where true starts.',
       approach='<p>This is the lower bound idea with a yes or no question instead of a list. Keep lo and hi. If mid is bad, the first bad version is mid or earlier, so hi = mid. If not, it is after mid, so lo = mid + 1. Stop when lo meets hi. Java uses lo + (hi − lo) / 2 because n can be close to the largest int.</p>',
       time='O(log n) calls', space='O(1)')
t.leet(374, 'e', 'p_guess', title='Guess Number Higher or Lower', url='https://leetcode.com/problems/guess-number-higher-or-lower/', diff='Easy',
       statement='<p>A number from 1 to n has been picked. Each call guess(num) returns −1 if num is too big, 1 if it is too small, and 0 if it is right. Return the picked number.</p>',
       example='n = 10, pick = 6  →  6\nn = 1, pick = 1   →  1\nn = 2, pick = 1   →  1',
       hint='Every answer of the judge throws away half of what is left.',
       approach='<p>Guess the middle of the range. Too big means the number is below mid, so hi = mid − 1. Too small means lo = mid + 1. For n = 100 this never needs more than 7 guesses, because 2<sup>7</sup> = 128 is more than 100.</p>',
       time='O(log n)', space='O(1)')
t.leet(875, 'm', 'p_koko', title='Koko Eating Bananas', url='https://leetcode.com/problems/koko-eating-bananas/', diff='Medium',
       statement='<p>There are piles of bananas, and guards come back in h hours. Each hour Koko picks one pile and eats k bananas from it, or the whole pile if it has fewer. Return the smallest whole number k that lets her finish in time.</p>',
       example='piles = [3, 6, 7, 11], h = 8       →  4\npiles = [30, 11, 23, 4, 20], h = 5  →  30\npiles = [30, 11, 23, 4, 20], h = 6  →  23',
       hint='If speed k is fast enough, every speed above k is fast enough too.',
       approach='<p>Binary search on the answer k between 1 and the biggest pile. For a guess k, the hours needed are the sum of ⌈pile ÷ k⌉. If that fits in h, try slower, otherwise try faster. The check is O(n) and there are about log(max pile) checks.</p>',
       time='O(n log m), m = biggest pile', space='O(1)')
t.leet(162, 'm', 'p_peak', title='Find Peak Element', url='https://leetcode.com/problems/find-peak-element/', diff='Medium',
       statement='<p>A peak is a value bigger than its neighbours. Neighbours are never equal, and you can imagine −∞ beyond both ends. Return the index of any peak in O(log n) time.</p>',
       example='[1, 2, 3, 1]           →  2\n[1, 2, 1, 3, 5, 6, 4]  →  5   (1 is also a peak)',
       hint='Compare nums[mid] with nums[mid + 1]. Walk uphill.',
       approach='<p>If nums[mid] &lt; nums[mid + 1], the slope rises to the right, and since the far end drops to −∞, there must be a peak on the right. Otherwise a peak is at mid or on its left. This is ternary search thinking with only one comparison per step.</p>',
       time='O(log n)', space='O(1)')
t.leet(410, 'h', 'p_split', title='Split Array Largest Sum', url='https://leetcode.com/problems/split-array-largest-sum/', diff='Hard',
       statement='<p>Split the list into k non empty pieces that keep their order, so that the largest piece sum is as small as possible. Return that smallest possible largest sum.</p>',
       example='[7, 2, 5, 10, 8], k = 2  →  18   ([7, 2, 5] and [10, 8])\n[1, 2, 3, 4, 5], k = 2   →  9\n[1, 4, 4], k = 3         →  4',
       hint='Turn it around: given a limit, how few pieces can you make?',
       approach='<p>The answer lies between the biggest number and the total. For a limit, cut greedily: keep adding numbers to the current piece until the next one would go over, then start a new piece. If that needs at most k pieces, the limit works, so try a smaller one. It is exactly the ship capacity lesson in another costume.</p>',
       time='O(n log s), s = total', space='O(1)')
t.leet(2187, 'h', 'p_trips', title='Minimum Time to Complete Trips', url='https://leetcode.com/problems/minimum-time-to-complete-trips/', diff='Medium',
       statement='<p>Bus i takes time[i] for one trip and the buses run at the same time, one trip after another. Return the least time by which all buses together have made at least totalTrips trips.</p>',
       example='time = [1, 2, 3], totalTrips = 5    →  3\ntime = [2], totalTrips = 1          →  2\ntime = [5, 10, 10], totalTrips = 9  →  25',
       hint='By time T, bus i has finished ⌊T ÷ time[i]⌋ trips.',
       approach='<p>More time never means fewer trips, so binary search on T. The upper end is the fastest bus times totalTrips, because that bus alone would finish by then. Count trips for mid. Enough trips means hi = mid, too few means lo = mid + 1. Use 64 bit numbers in Java because T can be very large.</p>',
       time='O(n log(t × k))', space='O(1)')
t.leet(1755, 'x', 'p_closest', title='Closest Subsequence Sum', url='https://leetcode.com/problems/closest-subsequence-sum/', diff='Hard',
       statement='<p>Choose any subsequence of the list, even an empty one, and add it up. Return the smallest possible value of |sum − goal|. The list has at most 40 numbers.</p>',
       example='[5, −7, 3, 5], goal = 6     →  0   (all four add up to 6)\n[7, −9, 15, −2], goal = −5  →  1\n[1, 2, 3], goal = −7        →  7',
       hint='2<sup>40</sup> is too many, but 2<sup>20</sup> twice is fine.',
       approach='<p>Meet in the middle. List every subset sum of the left half and of the right half, about a million each, and sort both. Then walk the left list upward and the right list downward with two pointers. If the pair is below the goal move left up, if above move right down, and keep the best distance seen.</p>',
       time='O(2<sup>n/2</sup> × n)', space='O(2<sup>n/2</sup>)')
t.leet(719, 'x', 'p_kdist', title='Find K-th Smallest Pair Distance', url='https://leetcode.com/problems/find-k-th-smallest-pair-distance/', diff='Hard',
       statement='<p>The distance of a pair is the absolute difference of its two numbers. Over all pairs i &lt; j, return the k-th smallest distance.</p>',
       example='[1, 3, 1], k = 1  →  0\n[1, 1, 1], k = 2  →  0\n[1, 6, 1], k = 3  →  5',
       hint='Do not list the pairs. Ask how many pairs have distance at most d.',
       approach='<p>Sort the list. For a distance d, count the pairs within d using two pointers: for every right end, move the left end until the gap fits, then add right − left. That count only grows as d grows, so binary search for the smallest d with a count of at least k.</p>',
       time='O(n log n + n log w), w = max − min', space='O(1) extra')

# ---------------------------------------------------------------- lessons
PARTS = [
    dict(id='search-answer', emoji='🚢', title='Binary search on the answer', html='''
<p>Plain binary search looks for a value in a sorted list. A far bigger idea is to binary search over <b>possible answers</b>. Ask a yes or no question about a guess, such as "can the ship carry every box in 5 days with capacity c?" If the answer is yes for c, it is also yes for every bigger c. The answers line up like no, no, no, yes, yes, yes, and binary search finds the first yes.</p>
<div class="viz" data-viz="pk" data-pk="ship"></div>
<div class="c3" data-k="ship" data-label="Smallest ship capacity for 5 days"></div>
<span class="eq">answer = the smallest c with ok(c) = yes &nbsp;&nbsp; steps ≈ log<sub>2</sub>( hi − lo ) checks</span>
<div class="tip">Look for words like "smallest maximum", "largest minimum", "least speed" or "least time". They usually mean binary search on the answer, plus a greedy check.</div>
<div class="exam">The method works only when the check is monotonic. Once a guess passes, every bigger guess must pass too, or every smaller one.</div>
'''),
    dict(id='bounds', emoji='🎯', title='Lower bound, upper bound and off by one', html='''
<p>Most binary search bugs are off by one mistakes. One safe template keeps a half open range lo up to hi, where hi is never checked. <b>Lower bound</b> is the first index whose value is at least x. <b>Upper bound</b> is the first index whose value is bigger than x. Their difference counts how many times x appears, and lower bound is also where x would be inserted to keep the list sorted.</p>
<div class="viz" data-viz="pk" data-pk="bounds"></div>
<div class="c3" data-k="bounds" data-label="Lower bound and upper bound"></div>
<div class="tw"><table class="jt"><tr><th>Language</th><th>Lower bound</th><th>Upper bound</th></tr>
<tr><td>Python</td><td><code>bisect.bisect_left(a, x)</code></td><td><code>bisect.bisect_right(a, x)</code></td></tr>
<tr><td>Java</td><td><code>TreeSet.ceiling(x)</code>, or write it</td><td><code>TreeSet.higher(x)</code>, or write it</td></tr>
<tr><td>C++</td><td><code>std::lower_bound</code></td><td><code>std::upper_bound</code></td></tr>
<tr><td>JavaScript and TypeScript</td><td colspan="2">no built in, write the six lines above</td></tr></table></div>
<div class="warn">Java's <code>Arrays.binarySearch</code> returns any matching index when a value repeats, not the first one. Use a lower bound when you need the first.</div>
'''),
    dict(id='ternary', emoji='⛰️', title='Ternary search on a hill', html='''
<p>Some functions go up and then come down, like the height of a ball thrown in the air. Such a function is called <b>unimodal</b>. To find its top, pick two points m1 and m2 that split the range into three parts. If f(m1) is lower than f(m2), the top cannot be left of m1, so throw that part away. Otherwise throw away the part right of m2. Each round keeps two thirds of the range.</p>
<div class="viz" data-viz="pk" data-pk="ternary"></div>
<div class="c3" data-k="ternary" data-label="Ternary search for the top of a hill"></div>
<span class="eq">after k rounds the range is ( 2 ÷ 3 )<sup>k</sup> of the start, so about log<sub>1.5</sub> n rounds</span>
<div class="tip">On whole numbers, you can also binary search on the slope: compare f(mid) with f(mid + 1). If it still rises, the top is to the right. LeetCode 162 Find Peak Element uses exactly this.</div>
'''),
    dict(id='exponential', emoji='🚀', title='Exponential and interpolation search', html='''
<p><b>Exponential search</b> helps when you do not know where a sorted list ends, such as a huge log file or an endless stream. Check positions 1, 2, 4, 8, 16 and so on until one of them passes the target. Now the target sits between the last two positions, and a normal binary search finishes the job. <b>Interpolation search</b> guesses where the value should be, the way you open a phone book near the back to find a name starting with W.</p>
<div class="viz" data-viz="pk" data-pk="expo"></div>
<div class="c3" data-k="expo" data-label="Exponential search and interpolation search"></div>
<div class="tw"><table class="jt"><tr><th>Search</th><th>Time</th><th>Best for</th></tr>
<tr><td>Binary</td><td>O(log n)</td><td>any sorted list with a known size</td></tr>
<tr><td>Exponential</td><td>O(log i), i = position of the target</td><td>unknown size, or a target near the front</td></tr>
<tr><td>Interpolation</td><td>O(log log n) on even data, O(n) worst</td><td>evenly spread numbers</td></tr></table></div>
<span class="eq">interpolation guess: pos = lo + ( x − a[lo] ) × ( hi − lo ) ÷ ( a[hi] − a[lo] )</span>
'''),
    dict(id='meet-middle', emoji='🤝', title='Meet in the middle', html='''
<p>Trying every subset of 40 numbers means 2<sup>40</sup>, about a trillion, subsets. <b>Meet in the middle</b> splits the list into two halves of 20. Each half has only 2<sup>20</sup>, about a million, subset sums. Sort one half, then for every sum in the other half, binary search for the partner that completes the target. Two friends digging a tunnel from both ends meet in the middle much sooner than one digger alone.</p>
<div class="viz" data-viz="pk" data-pk="mitm"></div>
<div class="c3" data-k="mitm" data-label="Count subsets with a given sum, half and half"></div>
<span class="eq">2<sup>n</sup> &nbsp;→&nbsp; 2 × 2<sup>n/2</sup> sums, plus 2<sup>n/2</sup> × log( 2<sup>n/2</sup> ) for the searches</span>
<div class="exam">Meet in the middle fits when n is around 30 to 40, too big for 2<sup>n</sup> but small enough for 2<sup>n/2</sup>. It also powers the classic attack on double DES encryption.</div>
'''),
    dict(id='real-numbers', emoji='📏', title='Binary search on real numbers', html='''
<p>Binary search also works on decimals. To find the square root of 2, start with the range 0 to 2. If mid × mid is less than 2, the root is bigger than mid, otherwise it is smaller or equal. With decimals there is no "next number", so stop after a fixed number of rounds instead. Each round halves the gap, so 60 rounds shrink it far below anything a double can show.</p>
<div class="viz" data-viz="pk" data-pk="realbs"></div>
<div class="c3" data-k="realbs" data-label="Square root and cube root by halving"></div>
<span class="eq">rounds needed = ⌈ log<sub>2</sub>( start gap ÷ precision ) ⌉ = ⌈ log<sub>2</sub>( 2 ÷ 10<sup>−6</sup> ) ⌉ = 21</span>
<div class="tip">A loop like <code>while hi − lo &gt; 1e-9</code> can run forever when the numbers are huge, because doubles cannot always get that close. A fixed count of rounds always stops.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay. Most of them hide a binary search behind a question about time, speed or size.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Tool</th></tr>
<tr><td><a href="#lc278">278. First Bad Version</a></td><td>Easy</td><td>first true</td></tr>
<tr><td><a href="#lc374">374. Guess Number Higher or Lower</a></td><td>Easy</td><td>classic halving</td></tr>
<tr><td><a href="#lc875">875. Koko Eating Bananas</a></td><td>Medium</td><td>search on the answer</td></tr>
<tr><td><a href="#lc162">162. Find Peak Element</a></td><td>Medium</td><td>walk uphill</td></tr>
<tr><td><a href="#lc410">410. Split Array Largest Sum</a></td><td>Hard</td><td>answer plus greedy check</td></tr>
<tr><td><a href="#lc2187">2187. Minimum Time to Complete Trips</a></td><td>Hard</td><td>search on time</td></tr>
<tr><td><a href="#lc1755">1755. Closest Subsequence Sum</a></td><td>Expert</td><td>meet in the middle</td></tr>
<tr><td><a href="#lc719">719. Find K-th Smallest Pair Distance</a></td><td>Expert</td><td>answer plus two pointers</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const pick = a => a[Math.floor(Math.random() * a.length)];
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));

  /* ---------- binary search on the answer: ship capacity ---------- */
  const BOX = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
  const loadDays = cap => { const day = []; let d = 1, load = 0; for (const w of BOX) { if (load + w > cap) { d++; load = 0; } load += w; day.push(d); } return day; };
  D.ship = el => PK.widget(el, {
    title: 'Guess a capacity, check it, halve the range', sub: 'Boxes weigh 1 to 10 and must go in order. Each guess loads the ship greedily and counts the days.',
    inputs: [{ k: 'd', label: 'Days allowed', type: 'num', val: 5, min: 1, max: 10, w: 70 }],
    random: () => ({ d: rnd(1, 10) }),
    check: v => Number.isInteger(v.d) && v.d >= 1 && v.d <= 10 ? '' : 'Pick between 1 and 10 days.',
    frames: ({ d }) => {
      let lo = Math.max(...BOX), hi = BOX.reduce((a, b) => a + b, 0);
      const F = [], tint = ['sel', 'look', 'mv', 'piv', 'yes', 'cur', 'ghost', 'done', 'win', 'no'];
      const pic = (day, cap) => [
        { t: 'row', label: cap ? `Boxes, coloured by the day they sail with capacity ${cap}` : 'Boxes in order', cells: BOX, cls: day ? Object.fromEntries(day.map((x, i) => [i, tint[(x - 1) % tint.length]])) : {}, tag: day ? Object.fromEntries(day.map((x, i) => [i, 'day ' + x])) : {} },
        { t: 'note', html: `Possible answers: <b>${lo}</b> to <b>${hi}</b>` },
      ];
      F.push({ mood: 'think', msg: `The answer is at least ${lo}, the heaviest box, and at most ${hi}, everything in one day. Search that range for ${d} day${d > 1 ? 's' : ''}.`, vars: { lo, hi }, layers: pic(null, 0) });
      while (lo < hi) {
        const mid = Math.floor((lo + hi) / 2), day = loadDays(mid), need = day[day.length - 1];
        if (need <= d) {
          F.push({ mood: 'happy', msg: `Capacity ${mid} needs ${need} day${need > 1 ? 's' : ''}. That fits, so the answer is ${mid} or smaller.`, vars: { lo, hi, mid, days: need }, layers: pic(day, mid) });
          hi = mid;
        } else {
          F.push({ mood: 'sad', msg: `Capacity ${mid} needs ${need} days, more than ${d}. Too small, so the answer is bigger than ${mid}.`, vars: { lo, hi, mid, days: need }, layers: pic(day, mid) });
          lo = mid + 1;
        }
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `The range closed at <b>${lo}</b>. That is the smallest capacity that sails everything in ${d} day${d > 1 ? 's' : ''}, found with only ${F.length - 1} checks.`, vars: { answer: lo }, layers: pic(loadDays(lo), lo) });
      return F;
    }
  });

  /* ---------- lower and upper bound ---------- */
  const BOUNDS_CODE = {
    python: ['def lower_bound(a, x):', '@init    lo, hi = 0, len(a)', '@loop    while lo < hi:', '@mid        mid = (lo + hi) // 2', '@cmp        if a[mid] < x:          # upper bound: a[mid] <= x', '@right            lo = mid + 1', '        else:', '@left            hi = mid', '@done    return lo'],
    java: ['static int lowerBound(int[] a, int x) {', '@init    int lo = 0, hi = a.length;', '@loop    while (lo < hi) {', '@mid        int mid = (lo + hi) >>> 1;', '@cmp        if (a[mid] < x)          // upper bound: a[mid] <= x', '@right            lo = mid + 1;', '        else', '@left            hi = mid;', '    }', '@done    return lo;', '}'],
    javascript: ['function lowerBound(a, x) {', '@init  let lo = 0, hi = a.length;', '@loop  while (lo < hi) {', '@mid    const mid = (lo + hi) >> 1;', '@cmp    if (a[mid] < x)          // upper bound: a[mid] <= x', '@right      lo = mid + 1;', '    else', '@left      hi = mid;', '  }', '@done  return lo;', '}'],
    typescript: ['function lowerBound(a: number[], x: number): number {', '@init  let lo = 0, hi = a.length;', '@loop  while (lo < hi) {', '@mid    const mid = (lo + hi) >> 1;', '@cmp    if (a[mid] < x)          // upper bound: a[mid] <= x', '@right      lo = mid + 1;', '    else', '@left      hi = mid;', '  }', '@done  return lo;', '}']
  };
  D.bounds = el => PK.widget(el, {
    title: 'First index at least x, or first index above x', sub: 'The range lo to hi is half open: hi itself is never checked. The loop stops when lo meets hi.',
    ask: 'In a phone contact list sorted by name, how do you jump straight to the first name starting with "R" without reading from the top?',
    rule: 'Check the middle, then throw away the half that cannot hold the answer', code: BOUNDS_CODE,
    inputs: [{ k: 'a', label: 'Sorted list', type: 'list', val: '1, 2, 4, 4, 4, 7, 9', w: 200 }, { k: 'x', label: 'x', type: 'num', val: 4, w: 60 },
             { k: 'm', label: 'Find', type: 'seg', val: 'lower', opts: [['lower', 'lower bound'], ['upper', 'upper bound']] }],
    random: () => { const a = Array.from({ length: rnd(6, 10) }, () => rnd(1, 12)).sort((p, q) => p - q); return { a, x: rnd(0, 13) }; },
    check: v => { const a = PK.parseList(v.a); if (!a || a.length < 1 || a.length > 12) return 'Type 1 to 12 numbers.'; for (let i = 1; i < a.length; i++) if (a[i] < a[i - 1]) return 'The list must be sorted from small to big.'; return Number.isFinite(v.x) ? '' : 'Type a number for x.'; },
    frames: ({ a, x, m }) => {
      a = PK.parseList(a);
      const F = [], low = m === 'lower', n = a.length;
      const pic = (lo, hi, mid, extra = {}) => {
        const cells = a.concat(['end']), cls = {}, ptr = {};
        cells.forEach((_, i) => { if (i < lo || i >= hi) cls[i] = 'done'; });
        cls[n] = 'ghost';
        if (mid !== undefined) cls[mid] = 'look';
        Object.assign(cls, extra);
        ptr[lo] = 'lo'; ptr[hi] = (ptr[hi] ? ptr[hi] + ' ' : '') + 'hi';
        if (mid !== undefined) ptr[mid] = (ptr[mid] ? ptr[mid] + ' ' : '') + 'mid';
        return [{ t: 'row', label: low ? `First index with value ≥ ${x}` : `First index with value > ${x}`, cells, cls, ptr }];
      };
      let lo = 0, hi = n;
      F.push({ mood: 'think', msg: `lo = 0, hi = ${n}, one past the end. The answer is somewhere in 0 to ${n}.`, vars: { lo, hi }, layers: pic(lo, hi), line: 'init', calc: `lo = 0, hi = ${n} → ${n} places left` });
      let checks = 0;
      while (lo < hi) {
        const mid = (lo + hi) >> 1, goRight = low ? a[mid] < x : a[mid] <= x;
        checks++;
        const was = [lo, hi];
        if (goRight) lo = mid + 1; else hi = mid;
        F.push({ mood: 'look', msg: `mid = ${mid}, a[mid] = ${a[mid]}. Is it ${low ? '&lt;' : '≤'} ${x}? ${goRight ? 'Yes, so the answer is after mid: lo = mid + 1.' : 'No, so mid could be the answer: hi = mid.'}`, vars: { lo: was[0], hi: was[1], mid }, layers: pic(was[0], was[1], mid),
          line: ['mid', 'cmp', goRight ? 'right' : 'left'],
          calc: [`mid = (${was[0]} + ${was[1]}) // 2 = ${mid}`, `${a[mid]} ${low ? '<' : '≤'} ${x} ? ${goRight ? `yes → lo = ${lo}` : `no → hi = ${hi}`}  (${hi - lo} left)`],
          calcSay: `mid is ${mid}. ${a[mid]} ${low ? 'less than' : 'at most'} ${x}? ${goRight ? 'Yes' : 'No'}. ${hi - lo} places left.` });
      }
      const found = low && lo < n && a[lo] === x;
      F.push({ mood: lo < n ? 'wow' : 'happy', fx: 'rain', msg: lo < n ? `lo meets hi at <b>${lo}</b>. ${low ? (found ? `a[${lo}] = ${x} is the first copy of ${x}.` : `${x} is not in the list, and ${lo} is where it would be inserted.`) : `a[${lo}] = ${a[lo]} is the first value bigger than ${x}.`}` : `lo meets hi at <b>${n}</b>, the end. ${low ? `Every value is smaller than ${x}.` : `No value is bigger than ${x}.`}`, vars: { answer: lo }, layers: pic(lo, lo, undefined, lo < n ? { [lo]: 'win' } : {}),
        line: 'done', calc: `lo == hi == ${lo} after ${checks} check${checks === 1 ? '' : 's'} (list of ${n})`,
        take: `Each check halves what is left, so ${n} items need at most ${Math.ceil(Math.log2(n + 1))} checks, and a million need only about 20. The list must be sorted for this to work.` });
      return F;
    }
  });

  /* ---------- ternary search ---------- */
  D.ternary = el => PK.widget(el, {
    title: 'Climb the hill by thirds', sub: 'Heights rise to one top and then fall. Compare two inside points and throw away the third that cannot hold the top.',
    inputs: [{ k: 'p', label: 'Hide the top at', type: 'num', val: 7, min: 0, max: 15, w: 70 }],
    random: () => ({ p: rnd(0, 15) }),
    check: v => Number.isInteger(v.p) && v.p >= 0 && v.p <= 15 ? '' : 'Pick a whole number from 0 to 15.',
    frames: ({ p }) => {
      const f = x => 40 - 2 * Math.abs(x - p) - (x > p ? 1 : 0), n = 16, vals = Array.from({ length: n }, (_, i) => f(i)), F = [];
      const pic = (lo, hi, extra = {}) => [{ t: 'bars', label: 'Height at each x', vals, cls: Object.assign(Object.fromEntries(vals.map((_, i) => [i, i < lo || i > hi ? 'done' : ''])), extra), max: 42 }];
      let lo = 0, hi = n - 1;
      F.push({ mood: 'think', msg: 'Sixteen points on a hill. We may look at heights, but we do not know where the top is.', vars: { lo, hi }, layers: pic(lo, hi) });
      while (hi - lo > 2) {
        const m1 = lo + Math.floor((hi - lo) / 3), m2 = hi - Math.floor((hi - lo) / 3);
        const left = f(m1) < f(m2);
        F.push({ mood: 'look', msg: `m1 = ${m1} has height ${f(m1)}, m2 = ${m2} has height ${f(m2)}. ${left ? `m1 is lower, so the top is right of m1.` : `m1 is not lower, so the top is left of m2.`}`, vars: { lo, hi, m1, m2 }, layers: pic(lo, hi, { [m1]: 'look', [m2]: 'piv' }) });
        if (left) lo = m1 + 1; else hi = m2 - 1;
        F.push({ mood: 'work', msg: `Keep x from ${lo} to ${hi}.`, vars: { lo, hi }, layers: pic(lo, hi) });
      }
      let best = lo;
      for (let x = lo; x <= hi; x++) if (f(x) > f(best)) best = x;
      F.push({ mood: 'wow', fx: 'rain', msg: `At most three points are left. Check them all: the top is at <b>x = ${best}</b> with height ${f(best)}.`, vars: { top: best }, layers: pic(lo, hi, { [best]: 'win' }) });
      return F;
    }
  });

  /* ---------- exponential search ---------- */
  const EA = [2, 5, 8, 12, 16, 23, 38, 56, 72, 91, 105, 120, 133, 150, 168, 190];
  D.expo = el => PK.widget(el, {
    title: 'Jump 1, 2, 4, 8, then search inside', sub: 'Pretend the end of the list is unknown. Double the bound until it passes the target, then binary search only that stretch.',
    inputs: [{ k: 'x', label: 'Find', type: 'num', val: 133, w: 80 }],
    random: () => ({ x: Math.random() < 0.75 ? pick(EA) : rnd(0, 200) }),
    check: v => Number.isFinite(v.x) ? '' : 'Type a number.',
    frames: ({ x }) => {
      const n = EA.length, F = [];
      const pic = (cls = {}, ptr = {}) => [{ t: 'row', label: 'Sorted list', cells: EA, cls, ptr, small: true }];
      if (EA[0] === x) { F.push({ mood: 'wow', fx: 'rain', msg: `a[0] is ${x}. Found at once.`, vars: {}, layers: pic({ 0: 'win' }) }); return F; }
      let b = 1;
      const seen = {};
      F.push({ mood: 'think', msg: `Look for ${x}. Start the bound at 1 and double it.`, vars: { bound: b }, layers: pic() });
      while (b < n && EA[b] < x) {
        seen[b] = 'done';
        F.push({ mood: 'work', msg: `a[${b}] = ${EA[b]} is smaller than ${x}. Double the bound to ${b * 2}.`, vars: { bound: b }, layers: pic(Object.assign({}, seen, { [b]: 'look' }), { [b]: 'bound' }) });
        b *= 2;
      }
      let lo = b >> 1, hi = Math.min(b, n - 1);
      const zone = () => Object.fromEntries(EA.map((_, i) => [i, i < lo || i > hi ? 'done' : 'sel']));
      F.push({ mood: 'look', msg: b < n ? `a[${b}] = ${EA[b]} is not smaller than ${x}. The target must be between index ${lo} and ${hi}.` : `The bound ${b} ran past the end. Search index ${lo} to ${hi}.`, vars: { lo, hi }, layers: pic(zone(), { [lo]: 'lo', [hi]: 'hi' }) });
      while (lo <= hi) {
        const mid = (lo + hi) >> 1;
        if (EA[mid] === x) { F.push({ mood: 'wow', fx: 'rain', msg: `a[${mid}] = ${x}. Found at index <b>${mid}</b>, without ever needing the length of the list.`, vars: { index: mid }, layers: pic(Object.assign(zone(), { [mid]: 'win' }), { [mid]: 'mid' }) }); return F; }
        F.push({ mood: 'look', msg: `mid = ${mid}, a[mid] = ${EA[mid]}, ${EA[mid] < x ? 'too small, go right' : 'too big, go left'}.`, vars: { lo, hi, mid }, layers: pic(Object.assign(zone(), { [mid]: 'look' }), { [lo]: 'lo', [hi]: 'hi', [mid]: 'mid' }) });
        if (EA[mid] < x) lo = mid + 1; else hi = mid - 1;
      }
      F.push({ mood: 'sad', fx: 'shake', msg: `The range is empty. ${x} is not in the list.`, vars: {}, layers: pic(Object.fromEntries(EA.map((_, i) => [i, 'done']))) });
      return F;
    }
  });

  /* ---------- meet in the middle ---------- */
  D.mitm = el => PK.widget(el, {
    title: 'Two halves, then match them up', sub: 'Each half lists its 8 subset sums. For every left sum, look up the partner it needs in the sorted right sums.',
    inputs: [{ k: 'a', label: 'Six numbers', type: 'list', val: '3, 34, 4, 12, 5, 2', w: 180 }, { k: 'g', label: 'Target', type: 'num', val: 9, w: 70 }],
    random: () => ({ a: Array.from({ length: 6 }, () => rnd(1, 15)), g: rnd(5, 30) }),
    check: v => { const a = PK.parseList(v.a); return a && a.length === 6 && a.every(x => Number.isInteger(x) && x >= 0 && x <= 99) && Number.isInteger(v.g) ? '' : 'Type exactly six whole numbers from 0 to 99 and a whole target.'; },
    frames: ({ a, g }) => {
      a = PK.parseList(a);
      const sums = xs => { let s = [0]; for (const x of xs) s = s.concat(s.map(y => y + x)); return s; };
      const L = sums(a.slice(0, 3)), R = sums(a.slice(3)).sort((p, q) => p - q), F = [];
      const pic = (lc = {}, rc = {}) => [
        { t: 'row', label: `Left half ${a.slice(0, 3).join(', ')}: all 8 subset sums`, cells: L, cls: lc, idx: false },
        { t: 'row', label: `Right half ${a.slice(3).join(', ')}: all 8 sums, sorted`, cells: R, cls: rc, idx: false },
      ];
      F.push({ mood: 'think', msg: `Checking all 64 subsets is slow for big lists. Instead list 8 sums per half, 16 in all, then match them to reach ${g}.`, vars: { target: g }, layers: pic() });
      let ways = 0;
      const winL = {}, winR = {};
      L.forEach((s, i) => {
        const need = g - s, hits = R.map((r, j) => r === need ? j : -1).filter(j => j >= 0);
        if (hits.length) { ways += hits.length; winL[i] = 'win'; hits.forEach(j => { winR[j] = 'win'; }); }
        F.push(hits.length
          ? { mood: 'happy', msg: `Left sum ${s} needs ${need} from the right. Binary search finds it ${hits.length > 1 ? hits.length + ' times' : ''}! Ways so far: ${ways}.`, vars: { left: s, need, ways }, layers: pic(Object.assign({}, winL, { [i]: 'yes' }), Object.assign({}, winR, Object.fromEntries(hits.map(j => [j, 'yes'])))) }
          : { mood: 'look', msg: `Left sum ${s} needs ${need} from the right. Not there.`, vars: { left: s, need, ways }, layers: pic(Object.assign({}, winL, { [i]: 'look' }), winR) });
      });
      F.push(ways
        ? { mood: 'wow', fx: 'rain', msg: `<b>${ways}</b> subset${ways > 1 ? 's add' : ' adds'} up to ${g}. With 40 numbers this trick turns a trillion subsets into two lists of about a million.`, vars: { ways }, layers: pic(winL, winR) }
        : { mood: 'sad', fx: 'shake', msg: `No subset adds up to ${g}. We learned that from 16 sums and 8 lookups.`, vars: { ways }, layers: pic() });
      return F;
    }
  });

  /* ---------- binary search on real numbers ---------- */
  D.realbs = el => PK.widget(el, {
    title: 'Halve the gap around a square root', sub: 'There is no next decimal, so run a fixed number of rounds. Each round halves the gap between lo and hi.',
    inputs: [{ k: 'n', label: 'Square root of', type: 'num', val: 2, min: 1, max: 1000, w: 80 }],
    random: () => ({ n: pick([2, 3, 5, 10, 50, 99, 200, 625]) }),
    check: v => Number.isFinite(v.n) && v.n >= 1 && v.n <= 1000 ? '' : 'Pick a number from 1 to 1000.',
    frames: ({ n }) => {
      let lo = 0, hi = n;
      const F = [], rows = [];
      const pic = cls => [{ t: 'grid', label: 'Each round: lo, mid, mid × mid and hi', rows: rows.slice(-6), clab: ['round', 'lo', 'mid', 'mid²', 'hi'], cls }];
      F.push({ mood: 'think', msg: `The square root of ${n} is somewhere between 0 and ${n}.`, vars: { lo, hi }, layers: [{ t: 'note', html: `Start: lo = 0, hi = ${n}` }] });
      for (let r = 1; r <= 12; r++) {
        const mid = (lo + hi) / 2, sq = mid * mid, small = sq < n;
        rows.push([r, lo.toFixed(5), mid.toFixed(5), sq.toFixed(4), hi.toFixed(5)]);
        const k = Math.min(rows.length, 6) - 1;
        F.push({ mood: 'work', msg: `Round ${r}: mid = ${mid.toFixed(5)} and mid² = ${sq.toFixed(4)}, ${small ? `below ${n}, so lo moves up to mid` : `not below ${n}, so hi moves down to mid`}.`, vars: { gap: (hi - lo).toFixed(6) }, layers: pic({ [k + ',' + (small ? 1 : 4)]: 'mv', [k + ',2']: 'look' }) });
        if (small) lo = mid; else hi = mid;
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `After 12 rounds the gap is ${(hi - lo).toFixed(6)}. The real answer is <b>${Math.sqrt(n).toFixed(6)}</b>, and about 20 more rounds give every decimal a double can hold.`, vars: { root: hi.toFixed(4) }, layers: pic({}) });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Halve what is left, even when nothing looks like a list',
    'panels': [
        {'s': [['e', '🚢'], ['t', 'no no yes yes', {'b': 1}]], 'h': 'On the answer', 't': 'Search the first guess that works.', 'more': 'Needs a monotonic check.'},
        {'s': [['e', '⛰️'], ['t', 'm1  m2', {'b': 1}]], 'h': 'Ternary', 't': 'Find the top of a hill.', 'more': 'Keep two thirds each round.'},
        {'s': [['e', '🚀'], ['t', '1 2 4 8', {'b': 1}]], 'h': 'Exponential', 't': 'Unknown end? Double first.', 'more': 'O(log i).'},
        {'s': [['e', '🤝'], ['t', '2^(n/2)', {'b': 1}]], 'h': 'Meet in the middle', 't': 'Split, list, match.', 'more': 'For n near 40.'},
    ],
    'remember': 'If a yes or no question flips only once as the guess grows, binary search can find the flip, whether the guesses are positions, speeds, times or decimals.',
}

REAL = [
    ['🐛', 'Finding the commit that broke the build', 'git bisect marks commits as good or bad and halves the range each time, so it finds the guilty commit among 1000 in about 10 tests.'],
    ['📦', 'Choosing a server size', 'Teams binary search the smallest number of servers or the least memory that keeps a load test under its time limit.'],
    ['🎚️', 'Tuning a game or a camera', 'A camera searches for the sharpest focus by comparing nearby positions and moving uphill, the same idea as ternary search.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to search techniques. Binary search is not only for finding a value in a sorted list. You will search over possible answers, write lower and upper bounds without off by one bugs, find the top of a hill with ternary search, search lists with no known end, split a huge search in two with meet in the middle, and find square roots by halving.'},
    {'id': 'search-answer', 'h': 'Search on the answer', 'en': 'Binary search on the answer guesses a value and asks a yes or no question about it, such as whether a ship of that size can carry everything in time. If a guess works, every bigger guess works too. So the answers line up as no, no, yes, yes, and binary search finds the first yes.'},
    {'id': 'bounds', 'h': 'Bounds', 'en': 'Lower bound is the first index whose value is at least x. Upper bound is the first index whose value is bigger than x. Keep a half open range where hi is never checked, and stop when lo meets hi. The difference of the two bounds counts the copies of x.'},
    {'id': 'ternary', 'h': 'Ternary search', 'en': 'Ternary search finds the top of a function that goes up and then down. Pick two inside points. If the left one is lower, the top cannot be on the far left, so drop that third. Otherwise drop the far right third. Each round keeps two thirds of the range.'},
    {'id': 'exponential', 'h': 'Exponential and interpolation', 'en': 'Exponential search checks positions one, two, four, eight and so on until it passes the target, then binary searches the last stretch. It works even when you do not know the length. Interpolation search guesses the position from the values, like opening a phone book near the right letter.'},
    {'id': 'meet-middle', 'h': 'Meet in the middle', 'en': 'Meet in the middle splits a list into two halves and lists every subset sum of each half. Sort one half. For each sum in the other half, binary search for the partner that completes the target. Two lists of two to the power n over two replace one huge list of two to the power n.'},
    {'id': 'real-numbers', 'h': 'Real numbers', 'en': 'Binary search works on decimals too. To find a square root, check whether mid times mid is below the number and move lo or hi to mid. Run a fixed number of rounds, because decimals have no next value. Sixty rounds are more than enough for a double.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode problems, from first bad version to the k-th smallest pair distance. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every solution line by line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each problem, ask what you could guess, and whether a yes for one guess means a yes for every bigger guess. If so, write the check first, then wrap a binary search around it. Open the hint if you are stuck.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'What must be true for binary search on the answer to work?', 'o': ['The input list is sorted', 'Once a guess passes the check, every bigger guess passes too', 'The answer is an even number', 'The check takes O(1) time'], 'a': 1, 'hint': 'The answers must line up as no, no, yes, yes.', 'why': 'Binary search needs a single flip point. A monotonic check gives exactly one.'},
    {'lv': 'e', 'q': 'In a = [1, 2, 4, 4, 4, 7, 9], what is the lower bound of 4?', 'o': ['1', '2', '4', '5'], 'a': 1, 'hint': 'The first index whose value is at least 4.', 'why': 'a[2] = 4 is the first value that is not smaller than 4.'},
    {'lv': 'e', 'q': 'Which kind of function can ternary search climb?', 'o': ['Any function', 'One that rises to a single top and then falls', 'Only straight lines', 'Only sorted lists'], 'a': 1, 'hint': 'It must have one peak.', 'why': 'Ternary search relies on the function being unimodal, so one comparison tells which side holds the top.'},
    {'lv': 'e', 'q': 'Exponential search checks which positions first?', 'o': ['0, 1, 2, 3', '1, 2, 4, 8, 16', 'The middle', 'The last position'], 'a': 1, 'hint': 'The bound doubles.', 'why': 'It doubles the bound until it passes the target, then binary searches inside.'},
    {'lv': 'm', 'q': 'What does upper bound minus lower bound of x tell you?', 'o': ['Where x is', 'How many times x appears', 'The biggest value', 'Nothing useful'], 'a': 1, 'hint': 'Both bounds wrap the block of copies of x.', 'why': 'Lower bound is the first copy and upper bound is one past the last, so their difference is the count.'},
    {'lv': 'm', 'q': 'For ship capacity, why is the smallest possible answer the heaviest box?', 'o': ['It is a rule of shipping', 'A smaller capacity could never carry that box at all', 'It makes the code shorter', 'It is not, the answer can be 1'], 'a': 1, 'hint': 'Boxes cannot be split.', 'why': 'Every box must fit on the ship by itself, so capacity is at least the heaviest box.'},
    {'lv': 'm', 'q': 'Each round of ternary search keeps how much of the range?', 'o': ['One half', 'Two thirds', 'One third', 'All of it'], 'a': 1, 'hint': 'One of three parts is thrown away.', 'why': 'Two points split the range into three parts, and one part is dropped each round.'},
    {'lv': 'm', 'q': 'Meet in the middle on 40 numbers lists about how many sums per half?', 'o': ['40', 'About one thousand', 'About one million', 'About one trillion'], 'a': 2, 'hint': '2 to the power 20.', 'why': '2²⁰ = 1,048,576, about a million per half.'},
    {'lv': 'h', 'q': 'Why stop real number binary search after a fixed count of rounds?', 'o': ['It is faster to type', 'A loop until hi − lo is tiny may never end because of rounding', 'Decimals cannot be compared', 'It gives a more exact answer'], 'a': 1, 'hint': 'Doubles cannot represent every gap.', 'why': 'For big values, the spacing between doubles can be larger than the target gap, so the loop could run forever.'},
    {'lv': 'h', 'q': 'What is the time of interpolation search on evenly spread data?', 'o': ['O(1)', 'O(log log n)', 'O(log n)', 'O(n)'], 'a': 1, 'hint': 'It is faster than binary search on even data.', 'why': 'On uniformly spread values the expected number of probes is about log log n. On bad data it can fall to O(n).'},
    {'lv': 'h', 'q': 'In Koko Eating Bananas, why is the biggest pile an upper end for k?', 'o': ['Koko cannot eat faster', 'At that speed every pile takes exactly one hour, the least possible', 'The rules say so', 'It is the average'], 'a': 1, 'hint': 'Eating faster than the biggest pile saves no time.', 'why': 'Each pile already takes one hour at that speed, so any faster speed gives the same hours.'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'import bisect\na = [1, 3, 3, 3, 8]\nprint(bisect.bisect_right(a, 3) - bisect.bisect_left(a, 3))', 'o': ['1', '3', '4', '2'], 'a': 1, 'hint': 'Count the 3s.', 'why': 'bisect_right gives 4 and bisect_left gives 1, so the count of 3s is 3.'},
    {'lv': 'x', 'q': 'Split Array Largest Sum: what does the greedy check count for a limit?', 'o': ['The largest sum', 'The fewest pieces with no piece above the limit', 'The number of zeros', 'The average piece'], 'a': 1, 'hint': 'Fill a piece until the next number would overflow it.', 'why': 'Greedy filling gives the fewest pieces for that limit, so the limit works if that count is at most k.'},
    {'lv': 'x', 'q': 'For k-th smallest pair distance, what is searched with binary search?', 'o': ['The index of the pair', 'The distance value d', 'The number k', 'The sorted list'], 'a': 1, 'hint': 'Count pairs within d.', 'why': 'The count of pairs with distance at most d grows with d, so binary search finds the first d whose count reaches k.'},
    {'lv': 'x', 'q': 'Why does Java code use lo + (hi − lo) / 2 instead of (lo + hi) / 2?', 'o': ['It is faster', 'lo + hi can overflow a 32 bit int', 'It rounds up', 'Java has no division'], 'a': 1, 'hint': 'Think about lo and hi near two billion.', 'why': 'If lo and hi are both large, their sum can pass the largest int and wrap to a negative number.'},
    {'lv': 'x', 'q': 'Exponential search finds a target at position i. About how many checks does it make?', 'o': ['O(1)', 'O(log i)', 'O(log n)', 'O(i)'], 'a': 1, 'hint': 'Doubling stops near i, then the search range has size about i.', 'why': 'Doubling takes about log i steps and the final binary search covers a range of about i, so both are O(log i).'},
]

CALC = [
    {'lv': 'e', 'q': 'Guess Number with n = 100. At most how many guesses does binary search need?', 'ans': '7', 'hint': 'The smallest k with 2^k ≥ 100.', 'steps': ['<span class="eq">2<sup>6</sup> = 64 &lt; 100 ≤ 128 = 2<sup>7</sup></span>', 'So 7 guesses are always enough.']},
    {'lv': 'e', 'q': 'a = [1, 2, 4, 4, 4, 7, 9]. What is the upper bound of 4?', 'ans': '5', 'hint': 'The first index whose value is bigger than 4.', 'steps': ['a[5] = 7 is the first value above 4.']},
    {'lv': 'm', 'q': 'Ship boxes 1 to 10 in order with capacity 15. How many days does it take?', 'ans': '5', 'hint': 'Fill each day until the next box would go over 15.', 'steps': ['Day 1: 1 + 2 + 3 + 4 + 5 = 15', 'Day 2: 6 + 7 = 13. Day 3: 8. Day 4: 9. Day 5: 10.']},
    {'lv': 'm', 'q': 'Koko has piles [3, 6, 7, 11] and eats 4 per hour. How many hours does she need?', 'ans': '8', 'hint': 'Add ⌈pile ÷ 4⌉ for each pile.', 'steps': ['<span class="eq">1 + 2 + 2 + 3 = 8</span>']},
    {'lv': 'h', 'q': 'Exponential search over 1000 sorted values finds its target at index 300. What is the last bound it checks before the binary search?', 'ans': '512', 'hint': 'Double from 1 until the bound passes 300.', 'steps': ['1, 2, 4, 8, 16, 32, 64, 128, 256 are all below 300.', 'The next bound, 512, passes it.']},
    {'lv': 'h', 'q': 'Interpolation search on [10, 20, 30, ..., 160] looks for 130 with lo = 0 and hi = 15. Which index does it probe first?', 'ans': '12', 'hint': 'lo + (x − a[lo]) × (hi − lo) ÷ (a[hi] − a[lo]).', 'steps': ['<span class="eq">0 + ( 130 − 10 ) × 15 ÷ ( 160 − 10 ) = 120 × 15 ÷ 150 = 12</span>', 'a[12] = 130, so one probe is enough.']},
    {'lv': 'x', 'q': 'Real binary search starts with a gap of 1000. How many halvings bring it below 0.001?', 'ans': '20', 'hint': 'The gap must shrink by a factor of a million.', 'steps': ['<span class="eq">1000 ÷ 2<sup>k</sup> &lt; 0.001 &nbsp;⇔&nbsp; 2<sup>k</sup> &gt; 10<sup>6</sup></span>', '<span class="eq">2<sup>19</sup> = 524,288 and 2<sup>20</sup> = 1,048,576, so k = 20</span>']},
    {'lv': 'x', 'q': 'Meet in the middle on 30 numbers. How many subset sums are listed in total for both halves?', 'ans': '65536', 'hint': 'Two halves of 15 numbers.', 'steps': ['<span class="eq">2 × 2<sup>15</sup> = 2 × 32768 = 65536</span>', 'Compare that with 2<sup>30</sup> ≈ 1.07 billion for brute force.']},
]

TALK = {
    'search-answer': 'Here is a puzzle from the shipping world. Boxes weighing one to ten must sail in order, and everything has to leave within five days. What is the smallest ship that can do it? We could try capacity ten, then eleven, then twelve, and so on. But notice something. If a capacity works, any bigger capacity also works. So if we lined up every possible capacity, the answers would read no, no, no, then yes, yes, yes forever. That is a sorted list of answers, even though nobody wrote it down. Binary search can find where no turns into yes. The smallest possible capacity is the heaviest box, ten, and the largest we would ever need is the total, fifty five. Check the middle with a simple greedy count of days, and throw away half the range each time. In the animation, five checks are enough to land on fifteen.',
    'bounds': 'Binary search is famous for being easy to explain and easy to get wrong. Most mistakes are off by one. A safe habit is the half open range. Keep lo as the first index that might be the answer, and hi as one past the last, so hi itself is never looked at. While lo is below hi, check the middle. For lower bound, if the middle value is smaller than x, the answer must be after it, so lo becomes mid plus one. Otherwise the middle might be the answer, so hi becomes mid. The loop ends when they meet, and that meeting point is the answer. Upper bound is the same, except it moves right while the value is smaller than or equal to x. In the list one, two, four, four, four, seven, nine, the bounds of four are two and five, so four appears three times.',
    'ternary': 'Throw a ball into the air. Its height goes up, reaches a top, then comes down. A function like that is called unimodal, and ternary search finds its top without trying every point. Pick two points inside the range, one a third of the way in and one two thirds of the way in. Compare their heights. If the left point is lower, the top cannot be to the left of it, because the hill was still climbing there. So we drop the left third. If the left point is not lower, the top cannot be to the right of the second point, so we drop the right third. Each round keeps two thirds of the range. When only three points are left, check them directly. On whole numbers there is a neat shortcut: compare a point with its right neighbour and move uphill, which is just binary search on the slope.',
    'exponential': 'Imagine searching a sorted list so long that you do not even know where it ends, like an endless log of timestamps. Binary search needs both ends, so start somewhere else. Check position one, then two, then four, then eight, doubling each time, until you land on a value that is not smaller than the target. Now the target must sit between the last two positions you checked, and a normal binary search finishes the job. This is exponential search, and it costs about log i steps, where i is where the target lives. Targets near the front are found extra fast. Interpolation search is a different trick. Instead of the middle, it guesses where the value should be from the numbers themselves, like opening a phone book near the end for a name starting with W. On evenly spread values it needs only a couple of probes. In the animation, a hundred thirty is found on the first try.',
    'meet-middle': 'Suppose you have forty numbers and want to know whether some of them add up to a target. Trying every subset means about a trillion checks, far too many. Meet in the middle cuts the problem in two. Split the numbers into two halves of twenty. Each half has only about a million subset sums, which a computer can list quickly. Sort the sums of one half. Now, for every sum on the left, the right half must supply exactly the target minus that sum. Binary search finds whether that partner exists, and how many times. A trillion becomes two lists of a million plus a million quick lookups. It is like two teams digging a tunnel from both ends of a mountain. In the animation, the numbers three, thirty four and four sit on the left, twelve, five and two sit on the right, and two subsets reach nine.',
    'real-numbers': 'Binary search does not need whole numbers. To find the square root of two, the answer must lie between zero and two. Take the middle, one. One times one is below two, so the root is bigger, and lo moves up to one. Next try one and a half. That squared is above two, so hi moves down. Every round halves the gap between lo and hi. With decimals there is no next number to stop at, so instead of looping until lo meets hi, run a fixed number of rounds. Sixty rounds shrink any reasonable gap below what a double can even show. Twenty one rounds are already enough for six decimal places when the gap starts at two. Waiting until the gap is tinier than some number can loop forever on big values, because doubles cannot always get that close. The animation shows the first twelve rounds for the number you pick.',
    'leetcode': 'The LeetCode problems in this chapter all hide a binary search. The easy ones are first bad version, which finds where false turns into true, and guess number higher or lower, the classic halving game. The medium ones are Koko eating bananas, which searches for the slowest speed that still finishes on time, and find peak element, which walks uphill on the slope. The hard ones are split array largest sum, which searches the limit and checks it with greedy cutting, and minimum time to complete trips, which searches the time itself. The expert ones are closest subsequence sum, solved with meet in the middle and two pointers, and the k-th smallest pair distance, which searches the distance and counts pairs with two pointers. Each one is solved in four languages, and you can replay every line of every solution.',
}

T = t.finish({
    'slug': 'search-techniques', 'title': 'Search Techniques', 'short': 'Search techniques', 'emoji': '🔎', 'topic': 'search-techniques', 'prefix': 'dsasrch',
    'module': ('🔁', 'Recursion and smart searching'),
    'lead': 'Binary search is much more than finding a value in a sorted list. Search over possible answers, write bounds with no off by one bugs, climb a hill with ternary search, search lists with no known end, split huge searches with meet in the middle and find square roots by halving.',
    'desc': 'Search techniques in DSA: binary search on the answer, lower and upper bound, ternary search, exponential and interpolation search, meet in the middle and binary search on real numbers, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 25,
    'summary': 'Binary search on the answer with a monotonic check, lower and upper bound templates, ternary search on unimodal functions, exponential and interpolation search, meet in the middle and binary search on real numbers. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['binary search on the answer', 'parametric search', 'lower bound', 'upper bound', 'bisect', 'off by one', 'ternary search', 'unimodal', 'exponential search', 'galloping search', 'interpolation search', 'meet in the middle', 'subset sum', 'binary search on real numbers', 'bisection method', 'koko eating bananas', 'split array largest sum'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('divide-and-conquer', 'divide-and-conquer', '✂️ Divide and conquer'),
    'next': ('trees', 'trees', '🌲 Trees'),
})
