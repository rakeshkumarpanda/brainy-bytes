# Segment trees and Fenwick trees in depth: recursive and iterative segment trees, lazy propagation,
# Fenwick trees, counting with a Fenwick tree and walking down a segment tree.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('segtree', py=r'''
a = [5, 3, 8, 6, 1, 4, 7, 2]
n = len(a)
tree = [0] * (4 * n)                            # node 1 is the root, children of k are 2k and 2k + 1


def build(k, lo, hi):
    if lo == hi:
        tree[k] = a[lo]                         # a leaf holds one value
        return
    mid = (lo + hi) // 2
    build(2 * k, lo, mid)
    build(2 * k + 1, mid + 1, hi)
    tree[k] = tree[2 * k] + tree[2 * k + 1]     # a parent holds the sum of its two halves


def query(k, lo, hi, l, r):
    if r < lo or hi < l:
        return 0                                # no overlap
    if l <= lo and hi <= r:
        return tree[k]                          # this whole block is inside the range
    mid = (lo + hi) // 2
    return query(2 * k, lo, mid, l, r) + query(2 * k + 1, mid + 1, hi, l, r)


def update(k, lo, hi, i, val):
    if lo == hi:
        tree[k] = val
        return
    mid = (lo + hi) // 2
    if i <= mid:
        update(2 * k, lo, mid, i, val)
    else:
        update(2 * k + 1, mid + 1, hi, i, val)
    tree[k] = tree[2 * k] + tree[2 * k + 1]     # fix the sums on the way back up


build(1, 0, n - 1)
print("sum of a[2..5]:", query(1, 0, n - 1, 2, 5))
print("sum of all:", query(1, 0, n - 1, 0, n - 1))
update(1, 0, n - 1, 3, 10)
print("after a[3] = 10, sum of a[2..5]:", query(1, 0, n - 1, 2, 5))
''', js=r'''
const a = [5, 3, 8, 6, 1, 4, 7, 2];
const n = a.length;
const tree = new Array(4 * n).fill(0);           // node 1 is the root, children of k are 2k and 2k + 1

function build(k, lo, hi) {
  if (lo === hi) { tree[k] = a[lo]; return; }    // a leaf holds one value
  const mid = (lo + hi) >> 1;
  build(2 * k, lo, mid);
  build(2 * k + 1, mid + 1, hi);
  tree[k] = tree[2 * k] + tree[2 * k + 1];       // a parent holds the sum of its two halves
}

function query(k, lo, hi, l, r) {
  if (r < lo || hi < l) return 0;                // no overlap
  if (l <= lo && hi <= r) return tree[k];        // this whole block is inside the range
  const mid = (lo + hi) >> 1;
  return query(2 * k, lo, mid, l, r) + query(2 * k + 1, mid + 1, hi, l, r);
}

function update(k, lo, hi, i, val) {
  if (lo === hi) { tree[k] = val; return; }
  const mid = (lo + hi) >> 1;
  if (i <= mid) update(2 * k, lo, mid, i, val); else update(2 * k + 1, mid + 1, hi, i, val);
  tree[k] = tree[2 * k] + tree[2 * k + 1];       // fix the sums on the way back up
}

build(1, 0, n - 1);
console.log("sum of a[2..5]:", query(1, 0, n - 1, 2, 5));
console.log("sum of all:", query(1, 0, n - 1, 0, n - 1));
update(1, 0, n - 1, 3, 10);
console.log("after a[3] = 10, sum of a[2..5]:", query(1, 0, n - 1, 2, 5));
''', java=r'''
public class SegmentTree {
    static int[] a = {5, 3, 8, 6, 1, 4, 7, 2};
    static int n = a.length;
    static int[] tree = new int[4 * n];              // node 1 is the root, children of k are 2k and 2k + 1

    static void build(int k, int lo, int hi) {
        if (lo == hi) { tree[k] = a[lo]; return; }   // a leaf holds one value
        int mid = (lo + hi) / 2;
        build(2 * k, lo, mid);
        build(2 * k + 1, mid + 1, hi);
        tree[k] = tree[2 * k] + tree[2 * k + 1];     // a parent holds the sum of its two halves
    }

    static int query(int k, int lo, int hi, int l, int r) {
        if (r < lo || hi < l) return 0;              // no overlap
        if (l <= lo && hi <= r) return tree[k];      // this whole block is inside the range
        int mid = (lo + hi) / 2;
        return query(2 * k, lo, mid, l, r) + query(2 * k + 1, mid + 1, hi, l, r);
    }

    static void update(int k, int lo, int hi, int i, int val) {
        if (lo == hi) { tree[k] = val; return; }
        int mid = (lo + hi) / 2;
        if (i <= mid) update(2 * k, lo, mid, i, val); else update(2 * k + 1, mid + 1, hi, i, val);
        tree[k] = tree[2 * k] + tree[2 * k + 1];     // fix the sums on the way back up
    }

    public static void main(String[] args) {
        build(1, 0, n - 1);
        System.out.println("sum of a[2..5]: " + query(1, 0, n - 1, 2, 5));
        System.out.println("sum of all: " + query(1, 0, n - 1, 0, n - 1));
        update(1, 0, n - 1, 3, 10);
        System.out.println("after a[3] = 10, sum of a[2..5]: " + query(1, 0, n - 1, 2, 5));
    }
}
''', ts=r'''
const a: number[] = [5, 3, 8, 6, 1, 4, 7, 2];
const n = a.length;
const tree: number[] = new Array(4 * n).fill(0);   // node 1 is the root, children of k are 2k and 2k + 1

function build(k: number, lo: number, hi: number): void {
  if (lo === hi) { tree[k] = a[lo]; return; }    // a leaf holds one value
  const mid = (lo + hi) >> 1;
  build(2 * k, lo, mid);
  build(2 * k + 1, mid + 1, hi);
  tree[k] = tree[2 * k] + tree[2 * k + 1];       // a parent holds the sum of its two halves
}

function query(k: number, lo: number, hi: number, l: number, r: number): number {
  if (r < lo || hi < l) return 0;                // no overlap
  if (l <= lo && hi <= r) return tree[k];        // this whole block is inside the range
  const mid = (lo + hi) >> 1;
  return query(2 * k, lo, mid, l, r) + query(2 * k + 1, mid + 1, hi, l, r);
}

function update(k: number, lo: number, hi: number, i: number, val: number): void {
  if (lo === hi) { tree[k] = val; return; }
  const mid = (lo + hi) >> 1;
  if (i <= mid) update(2 * k, lo, mid, i, val); else update(2 * k + 1, mid + 1, hi, i, val);
  tree[k] = tree[2 * k] + tree[2 * k + 1];       // fix the sums on the way back up
}

build(1, 0, n - 1);
console.log("sum of a[2..5]:", query(1, 0, n - 1, 2, 5));
console.log("sum of all:", query(1, 0, n - 1, 0, n - 1));
update(1, 0, n - 1, 3, 10);
console.log("after a[3] = 10, sum of a[2..5]:", query(1, 0, n - 1, 2, 5));
''')

t.code('segiter', py=r'''
a = [5, 3, 8, 6, 1, 4, 7, 2]
n = len(a)
tree = [0] * n + a                              # leaves live at n .. 2n - 1
for k in range(n - 1, 0, -1):
    tree[k] = min(tree[2 * k], tree[2 * k + 1])
print("tree:", tree[1:])


def update(i, val):
    k = i + n
    tree[k] = val
    while k > 1:                                # climb to the root, fixing each parent
        k //= 2
        tree[k] = min(tree[2 * k], tree[2 * k + 1])


def query(l, r):                                # minimum of a[l .. r - 1]
    best = float("inf")
    l += n
    r += n
    while l < r:
        if l % 2 == 1:                          # l is a right child: take it and step past it
            best = min(best, tree[l])
            l += 1
        if r % 2 == 1:                          # r is a right child: take its left neighbour
            r -= 1
            best = min(best, tree[r])
        l //= 2
        r //= 2
    return best


print("min of a[1..5]:", query(1, 6))
update(4, 9)
print("after a[4] = 9, min of a[1..5]:", query(1, 6))
''', js=r'''
const a = [5, 3, 8, 6, 1, 4, 7, 2];
const n = a.length;
const tree = new Array(n).fill(0).concat(a);     // leaves live at n .. 2n - 1
for (let k = n - 1; k > 0; k--) tree[k] = Math.min(tree[2 * k], tree[2 * k + 1]);
console.log("tree:", `[${tree.slice(1).join(", ")}]`);

function update(i, val) {
  let k = i + n;
  tree[k] = val;
  while (k > 1) { k >>= 1; tree[k] = Math.min(tree[2 * k], tree[2 * k + 1]); }   // fix each parent
}

function query(l, r) {                           // minimum of a[l .. r - 1]
  let best = Infinity;
  for (l += n, r += n; l < r; l >>= 1, r >>= 1) {
    if (l & 1) best = Math.min(best, tree[l++]); // l is a right child: take it and step past it
    if (r & 1) best = Math.min(best, tree[--r]); // r is a right child: take its left neighbour
  }
  return best;
}

console.log("min of a[1..5]:", query(1, 6));
update(4, 9);
console.log("after a[4] = 9, min of a[1..5]:", query(1, 6));
''', java=r'''
import java.util.*;

public class IterativeSegTree {
    static int[] a = {5, 3, 8, 6, 1, 4, 7, 2};
    static int n = a.length;
    static int[] tree = new int[2 * n];              // leaves live at n .. 2n - 1

    static void update(int i, int val) {
        int k = i + n;
        tree[k] = val;
        while (k > 1) { k /= 2; tree[k] = Math.min(tree[2 * k], tree[2 * k + 1]); }   // fix each parent
    }

    static int query(int l, int r) {                 // minimum of a[l .. r - 1]
        int best = Integer.MAX_VALUE;
        for (l += n, r += n; l < r; l /= 2, r /= 2) {
            if (l % 2 == 1) best = Math.min(best, tree[l++]);   // l is a right child: take it, step past
            if (r % 2 == 1) best = Math.min(best, tree[--r]);   // r is a right child: take its neighbour
        }
        return best;
    }

    public static void main(String[] args) {
        for (int i = 0; i < n; i++) tree[n + i] = a[i];
        for (int k = n - 1; k > 0; k--) tree[k] = Math.min(tree[2 * k], tree[2 * k + 1]);
        System.out.println("tree: " + Arrays.toString(Arrays.copyOfRange(tree, 1, 2 * n)));
        System.out.println("min of a[1..5]: " + query(1, 6));
        update(4, 9);
        System.out.println("after a[4] = 9, min of a[1..5]: " + query(1, 6));
    }
}
''', ts=r'''
const a: number[] = [5, 3, 8, 6, 1, 4, 7, 2];
const n = a.length;
const tree: number[] = new Array(n).fill(0).concat(a);   // leaves live at n .. 2n - 1
for (let k = n - 1; k > 0; k--) tree[k] = Math.min(tree[2 * k], tree[2 * k + 1]);
console.log("tree:", `[${tree.slice(1).join(", ")}]`);

function update(i: number, val: number): void {
  let k = i + n;
  tree[k] = val;
  while (k > 1) { k >>= 1; tree[k] = Math.min(tree[2 * k], tree[2 * k + 1]); }   // fix each parent
}

function query(l: number, r: number): number {   // minimum of a[l .. r - 1]
  let best = Infinity;
  for (l += n, r += n; l < r; l >>= 1, r >>= 1) {
    if (l & 1) best = Math.min(best, tree[l++]); // l is a right child: take it and step past it
    if (r & 1) best = Math.min(best, tree[--r]); // r is a right child: take its left neighbour
  }
  return best;
}

console.log("min of a[1..5]:", query(1, 6));
update(4, 9);
console.log("after a[4] = 9, min of a[1..5]:", query(1, 6));
''')

t.code('lazy', py=r'''
n = 8
total = [0] * (4 * n)                           # sum of each block
pending = [0] * (4 * n)                         # an add that is owed to the children of each block


def push(k, lo, hi):
    if pending[k]:
        mid = (lo + hi) // 2
        for child, size in ((2 * k, mid - lo + 1), (2 * k + 1, hi - mid)):
            total[child] += pending[k] * size   # hand the delayed add one level down
            pending[child] += pending[k]
        pending[k] = 0


def add(k, lo, hi, l, r, v):
    if r < lo or hi < l:
        return
    if l <= lo and hi <= r:                     # the whole block gets v: note it here and stop
        total[k] += v * (hi - lo + 1)
        pending[k] += v
        return
    push(k, lo, hi)
    mid = (lo + hi) // 2
    add(2 * k, lo, mid, l, r, v)
    add(2 * k + 1, mid + 1, hi, l, r, v)
    total[k] = total[2 * k] + total[2 * k + 1]


def query(k, lo, hi, l, r):
    if r < lo or hi < l:
        return 0
    if l <= lo and hi <= r:
        return total[k]
    push(k, lo, hi)
    mid = (lo + hi) // 2
    return query(2 * k, lo, mid, l, r) + query(2 * k + 1, mid + 1, hi, l, r)


add(1, 0, n - 1, 1, 4, 3)                       # add 3 to positions 1..4
add(1, 0, n - 1, 3, 6, 2)                       # add 2 to positions 3..6
for l, r in ((0, 7), (3, 4), (5, 7)):
    print(f"sum of {l}..{r}:", query(1, 0, n - 1, l, r))
''', js=r'''
const n = 8;
const total = new Array(4 * n).fill(0);          // sum of each block
const pending = new Array(4 * n).fill(0);        // an add owed to the children of each block

function push(k, lo, hi) {
  if (!pending[k]) return;
  const mid = (lo + hi) >> 1;
  for (const [child, size] of [[2 * k, mid - lo + 1], [2 * k + 1, hi - mid]]) {
    total[child] += pending[k] * size;           // hand the delayed add one level down
    pending[child] += pending[k];
  }
  pending[k] = 0;
}

function add(k, lo, hi, l, r, v) {
  if (r < lo || hi < l) return;
  if (l <= lo && hi <= r) { total[k] += v * (hi - lo + 1); pending[k] += v; return; }   // note it, stop
  push(k, lo, hi);
  const mid = (lo + hi) >> 1;
  add(2 * k, lo, mid, l, r, v);
  add(2 * k + 1, mid + 1, hi, l, r, v);
  total[k] = total[2 * k] + total[2 * k + 1];
}

function query(k, lo, hi, l, r) {
  if (r < lo || hi < l) return 0;
  if (l <= lo && hi <= r) return total[k];
  push(k, lo, hi);
  const mid = (lo + hi) >> 1;
  return query(2 * k, lo, mid, l, r) + query(2 * k + 1, mid + 1, hi, l, r);
}

add(1, 0, n - 1, 1, 4, 3);                       // add 3 to positions 1..4
add(1, 0, n - 1, 3, 6, 2);                       // add 2 to positions 3..6
for (const [l, r] of [[0, 7], [3, 4], [5, 7]]) console.log(`sum of ${l}..${r}:`, query(1, 0, n - 1, l, r));
''', java=r'''
public class LazySegTree {
    static int n = 8;
    static long[] total = new long[4 * n];           // sum of each block
    static long[] pending = new long[4 * n];         // an add owed to the children of each block

    static void push(int k, int lo, int hi) {
        if (pending[k] == 0) return;
        int mid = (lo + hi) / 2;
        total[2 * k] += pending[k] * (mid - lo + 1);   // hand the delayed add one level down
        pending[2 * k] += pending[k];
        total[2 * k + 1] += pending[k] * (hi - mid);
        pending[2 * k + 1] += pending[k];
        pending[k] = 0;
    }

    static void add(int k, int lo, int hi, int l, int r, long v) {
        if (r < lo || hi < l) return;
        if (l <= lo && hi <= r) { total[k] += v * (hi - lo + 1); pending[k] += v; return; }   // note it, stop
        push(k, lo, hi);
        int mid = (lo + hi) / 2;
        add(2 * k, lo, mid, l, r, v);
        add(2 * k + 1, mid + 1, hi, l, r, v);
        total[k] = total[2 * k] + total[2 * k + 1];
    }

    static long query(int k, int lo, int hi, int l, int r) {
        if (r < lo || hi < l) return 0;
        if (l <= lo && hi <= r) return total[k];
        push(k, lo, hi);
        int mid = (lo + hi) / 2;
        return query(2 * k, lo, mid, l, r) + query(2 * k + 1, mid + 1, hi, l, r);
    }

    public static void main(String[] args) {
        add(1, 0, n - 1, 1, 4, 3);                    // add 3 to positions 1..4
        add(1, 0, n - 1, 3, 6, 2);                    // add 2 to positions 3..6
        int[][] qs = {{0, 7}, {3, 4}, {5, 7}};
        for (int[] q : qs) System.out.println("sum of " + q[0] + ".." + q[1] + ": " + query(1, 0, n - 1, q[0], q[1]));
    }
}
''', ts=r'''
const n = 8;
const total: number[] = new Array(4 * n).fill(0);     // sum of each block
const pending: number[] = new Array(4 * n).fill(0);   // an add owed to the children of each block

function push(k: number, lo: number, hi: number): void {
  if (!pending[k]) return;
  const mid = (lo + hi) >> 1;
  for (const [child, size] of [[2 * k, mid - lo + 1], [2 * k + 1, hi - mid]]) {
    total[child] += pending[k] * size;           // hand the delayed add one level down
    pending[child] += pending[k];
  }
  pending[k] = 0;
}

function add(k: number, lo: number, hi: number, l: number, r: number, v: number): void {
  if (r < lo || hi < l) return;
  if (l <= lo && hi <= r) { total[k] += v * (hi - lo + 1); pending[k] += v; return; }   // note it, stop
  push(k, lo, hi);
  const mid = (lo + hi) >> 1;
  add(2 * k, lo, mid, l, r, v);
  add(2 * k + 1, mid + 1, hi, l, r, v);
  total[k] = total[2 * k] + total[2 * k + 1];
}

function query(k: number, lo: number, hi: number, l: number, r: number): number {
  if (r < lo || hi < l) return 0;
  if (l <= lo && hi <= r) return total[k];
  push(k, lo, hi);
  const mid = (lo + hi) >> 1;
  return query(2 * k, lo, mid, l, r) + query(2 * k + 1, mid + 1, hi, l, r);
}

add(1, 0, n - 1, 1, 4, 3);                       // add 3 to positions 1..4
add(1, 0, n - 1, 3, 6, 2);                       // add 2 to positions 3..6
for (const [l, r] of [[0, 7], [3, 4], [5, 7]]) console.log(`sum of ${l}..${r}:`, query(1, 0, n - 1, l, r));
''')

t.code('fenwick', py=r'''
a = [3, 2, -1, 6, 5, 4, -3, 3]                  # positions 1 to 8
n = len(a)
bit = [0] * (n + 1)


def add(i, delta):                              # add delta at position i
    path = []
    while i <= n:
        bit[i] += delta
        path.append(i)
        i += i & -i                             # jump to the next box that also covers i
    return path


def prefix(i):                                  # sum of positions 1..i
    s, path = 0, []
    while i > 0:
        s += bit[i]
        path.append(i)
        i -= i & -i                             # drop the lowest set bit
    return s, path


for i, x in enumerate(a, 1):
    add(i, x)
print("bit:", bit[1:])
s, path = prefix(7)
print(f"sum of 1..7 = {s}, boxes read {path}")
s5, _ = prefix(5)
s2, _ = prefix(2)
print("sum of 3..5 =", s5 - s2)
print("add 10 at 3, boxes changed", add(3, 10))
print("sum of 1..7 =", prefix(7)[0])
''', js=r'''
const a = [3, 2, -1, 6, 5, 4, -3, 3];            // positions 1 to 8
const n = a.length;
const bit = new Array(n + 1).fill(0);

function add(i, delta) {                         // add delta at position i
  const path = [];
  for (; i <= n; i += i & -i) { bit[i] += delta; path.push(i); }   // next box that also covers i
  return path;
}

function prefix(i) {                             // sum of positions 1..i
  let s = 0;
  const path = [];
  for (; i > 0; i -= i & -i) { s += bit[i]; path.push(i); }        // drop the lowest set bit
  return [s, path];
}

a.forEach((x, k) => add(k + 1, x));
console.log("bit:", `[${bit.slice(1).join(", ")}]`);
const [s, path] = prefix(7);
console.log(`sum of 1..7 = ${s}, boxes read [${path.join(", ")}]`);
console.log("sum of 3..5 =", prefix(5)[0] - prefix(2)[0]);
console.log("add 10 at 3, boxes changed", `[${add(3, 10).join(", ")}]`);
console.log("sum of 1..7 =", prefix(7)[0]);
''', java=r'''
import java.util.*;

public class Fenwick {
    static int[] a = {3, 2, -1, 6, 5, 4, -3, 3};     // positions 1 to 8
    static int n = a.length;
    static int[] bit = new int[n + 1];

    static List<Integer> add(int i, int delta) {     // add delta at position i
        List<Integer> path = new ArrayList<>();
        for (; i <= n; i += i & -i) { bit[i] += delta; path.add(i); }   // next box that also covers i
        return path;
    }

    static List<Integer> lastPath = new ArrayList<>();

    static int prefix(int i) {                       // sum of positions 1..i
        int s = 0;
        lastPath = new ArrayList<>();
        for (; i > 0; i -= i & -i) { s += bit[i]; lastPath.add(i); }   // drop the lowest set bit
        return s;
    }

    public static void main(String[] args) {
        for (int k = 0; k < n; k++) add(k + 1, a[k]);
        System.out.println("bit: " + Arrays.toString(Arrays.copyOfRange(bit, 1, n + 1)));
        int s = prefix(7);
        System.out.println("sum of 1..7 = " + s + ", boxes read " + lastPath);
        System.out.println("sum of 3..5 = " + (prefix(5) - prefix(2)));
        System.out.println("add 10 at 3, boxes changed " + add(3, 10));
        System.out.println("sum of 1..7 = " + prefix(7));
    }
}
''', ts=r'''
const a: number[] = [3, 2, -1, 6, 5, 4, -3, 3];  // positions 1 to 8
const n = a.length;
const bit: number[] = new Array(n + 1).fill(0);

function add(i: number, delta: number): number[] {   // add delta at position i
  const path: number[] = [];
  for (; i <= n; i += i & -i) { bit[i] += delta; path.push(i); }   // next box that also covers i
  return path;
}

function prefix(i: number): [number, number[]] {   // sum of positions 1..i
  let s = 0;
  const path: number[] = [];
  for (; i > 0; i -= i & -i) { s += bit[i]; path.push(i); }        // drop the lowest set bit
  return [s, path];
}

a.forEach((x, k) => add(k + 1, x));
console.log("bit:", `[${bit.slice(1).join(", ")}]`);
const [s, path] = prefix(7);
console.log(`sum of 1..7 = ${s}, boxes read [${path.join(", ")}]`);
console.log("sum of 3..5 =", prefix(5)[0] - prefix(2)[0]);
console.log("add 10 at 3, boxes changed", `[${add(3, 10).join(", ")}]`);
console.log("sum of 1..7 =", prefix(7)[0]);
''')

t.code('inversions', py=r'''
def count_inversions(arr):
    ranks = {v: i + 1 for i, v in enumerate(sorted(set(arr)))}   # squeeze values into 1..m
    m = len(ranks)
    bit = [0] * (m + 1)
    seen, inv = 0, 0
    for x in arr:
        r, smaller_or_equal = ranks[x], 0
        i = r
        while i > 0:                            # how many earlier values are <= x
            smaller_or_equal += bit[i]
            i -= i & -i
        inv += seen - smaller_or_equal          # the rest of the earlier values are bigger than x
        i = r
        while i <= m:
            bit[i] += 1
            i += i & -i
        seen += 1
    return inv


for arr in ([8, 4, 2, 1], [3, 1, 2], [100, 5, 50, 5], [1, 2, 3]):
    print(arr, "inversions:", count_inversions(arr))
''', js=r'''
function countInversions(arr) {
  const vals = [...new Set(arr)].sort((p, q) => p - q);
  const ranks = new Map(vals.map((v, i) => [v, i + 1]));   // squeeze values into 1..m
  const m = vals.length, bit = new Array(m + 1).fill(0);
  let seen = 0, inv = 0;
  for (const x of arr) {
    const r = ranks.get(x);
    let le = 0;
    for (let i = r; i > 0; i -= i & -i) le += bit[i];   // how many earlier values are <= x
    inv += seen - le;                            // the rest of the earlier values are bigger than x
    for (let i = r; i <= m; i += i & -i) bit[i]++;
    seen++;
  }
  return inv;
}

for (const arr of [[8, 4, 2, 1], [3, 1, 2], [100, 5, 50, 5], [1, 2, 3]])
  console.log(`[${arr.join(", ")}]`, "inversions:", countInversions(arr));
''', java=r'''
import java.util.*;

public class FenwickInversions {
    static long countInversions(int[] arr) {
        int[] vals = Arrays.stream(arr).distinct().sorted().toArray();   // squeeze values into 1..m
        int m = vals.length;
        int[] bit = new int[m + 1];
        long inv = 0;
        int seen = 0;
        for (int x : arr) {
            int r = Arrays.binarySearch(vals, x) + 1, le = 0;
            for (int i = r; i > 0; i -= i & -i) le += bit[i];        // how many earlier values are <= x
            inv += seen - le;                                        // the rest are bigger than x
            for (int i = r; i <= m; i += i & -i) bit[i]++;
            seen++;
        }
        return inv;
    }

    public static void main(String[] args) {
        int[][] all = {{8, 4, 2, 1}, {3, 1, 2}, {100, 5, 50, 5}, {1, 2, 3}};
        for (int[] arr : all) System.out.println(Arrays.toString(arr) + " inversions: " + countInversions(arr));
    }
}
''', ts=r'''
function countInversions(arr: number[]): number {
  const vals = [...new Set(arr)].sort((p, q) => p - q);
  const ranks = new Map<number, number>(vals.map((v, i) => [v, i + 1]));   // squeeze values into 1..m
  const m = vals.length, bit: number[] = new Array(m + 1).fill(0);
  let seen = 0, inv = 0;
  for (const x of arr) {
    const r = ranks.get(x)!;
    let le = 0;
    for (let i = r; i > 0; i -= i & -i) le += bit[i];   // how many earlier values are <= x
    inv += seen - le;                            // the rest of the earlier values are bigger than x
    for (let i = r; i <= m; i += i & -i) bit[i]++;
    seen++;
  }
  return inv;
}

for (const arr of [[8, 4, 2, 1], [3, 1, 2], [100, 5, 50, 5], [1, 2, 3]])
  console.log(`[${arr.join(", ")}]`, "inversions:", countInversions(arr));
''')

t.code('descend', py=r'''
a = [2, 7, 1, 8, 2, 8, 1, 8]
n = len(a)
mx = [0] * (4 * n)                              # maximum of each block


def build(k, lo, hi):
    if lo == hi:
        mx[k] = a[lo]
        return
    mid = (lo + hi) // 2
    build(2 * k, lo, mid)
    build(2 * k + 1, mid + 1, hi)
    mx[k] = max(mx[2 * k], mx[2 * k + 1])


def first_at_least(k, lo, hi, x):              # leftmost index with a[i] >= x, or -1
    if mx[k] < x:
        return -1                               # nothing in this block is big enough: skip it whole
    if lo == hi:
        return lo
    mid = (lo + hi) // 2
    if mx[2 * k] >= x:                          # the left half has one, so the answer is there
        return first_at_least(2 * k, lo, mid, x)
    return first_at_least(2 * k + 1, mid + 1, hi, x)


def set_value(k, lo, hi, i, v):
    if lo == hi:
        mx[k] = v
        return
    mid = (lo + hi) // 2
    if i <= mid:
        set_value(2 * k, lo, mid, i, v)
    else:
        set_value(2 * k + 1, mid + 1, hi, i, v)
    mx[k] = max(mx[2 * k], mx[2 * k + 1])


build(1, 0, n - 1)
for x in (5, 8, 9):
    print(f"first value >= {x} at index", first_at_least(1, 0, n - 1, x))
set_value(1, 0, n - 1, 1, 0)
print("after a[1] = 0, first value >= 5 at index", first_at_least(1, 0, n - 1, 5))
''', js=r'''
const a = [2, 7, 1, 8, 2, 8, 1, 8];
const n = a.length;
const mx = new Array(4 * n).fill(0);             // maximum of each block

function build(k, lo, hi) {
  if (lo === hi) { mx[k] = a[lo]; return; }
  const mid = (lo + hi) >> 1;
  build(2 * k, lo, mid);
  build(2 * k + 1, mid + 1, hi);
  mx[k] = Math.max(mx[2 * k], mx[2 * k + 1]);
}

function firstAtLeast(k, lo, hi, x) {            // leftmost index with a[i] >= x, or -1
  if (mx[k] < x) return -1;                      // nothing in this block is big enough: skip it whole
  if (lo === hi) return lo;
  const mid = (lo + hi) >> 1;
  if (mx[2 * k] >= x) return firstAtLeast(2 * k, lo, mid, x);   // the left half has one
  return firstAtLeast(2 * k + 1, mid + 1, hi, x);
}

function setValue(k, lo, hi, i, v) {
  if (lo === hi) { mx[k] = v; return; }
  const mid = (lo + hi) >> 1;
  if (i <= mid) setValue(2 * k, lo, mid, i, v); else setValue(2 * k + 1, mid + 1, hi, i, v);
  mx[k] = Math.max(mx[2 * k], mx[2 * k + 1]);
}

build(1, 0, n - 1);
for (const x of [5, 8, 9]) console.log(`first value >= ${x} at index`, firstAtLeast(1, 0, n - 1, x));
setValue(1, 0, n - 1, 1, 0);
console.log("after a[1] = 0, first value >= 5 at index", firstAtLeast(1, 0, n - 1, 5));
''', java=r'''
public class SegTreeDescend {
    static int[] a = {2, 7, 1, 8, 2, 8, 1, 8};
    static int n = a.length;
    static int[] mx = new int[4 * n];                // maximum of each block

    static void build(int k, int lo, int hi) {
        if (lo == hi) { mx[k] = a[lo]; return; }
        int mid = (lo + hi) / 2;
        build(2 * k, lo, mid);
        build(2 * k + 1, mid + 1, hi);
        mx[k] = Math.max(mx[2 * k], mx[2 * k + 1]);
    }

    static int firstAtLeast(int k, int lo, int hi, int x) {   // leftmost index with a[i] >= x, or -1
        if (mx[k] < x) return -1;                    // nothing in this block is big enough: skip it
        if (lo == hi) return lo;
        int mid = (lo + hi) / 2;
        if (mx[2 * k] >= x) return firstAtLeast(2 * k, lo, mid, x);   // the left half has one
        return firstAtLeast(2 * k + 1, mid + 1, hi, x);
    }

    static void setValue(int k, int lo, int hi, int i, int v) {
        if (lo == hi) { mx[k] = v; return; }
        int mid = (lo + hi) / 2;
        if (i <= mid) setValue(2 * k, lo, mid, i, v); else setValue(2 * k + 1, mid + 1, hi, i, v);
        mx[k] = Math.max(mx[2 * k], mx[2 * k + 1]);
    }

    public static void main(String[] args) {
        build(1, 0, n - 1);
        for (int x : new int[]{5, 8, 9}) System.out.println("first value >= " + x + " at index " + firstAtLeast(1, 0, n - 1, x));
        setValue(1, 0, n - 1, 1, 0);
        System.out.println("after a[1] = 0, first value >= 5 at index " + firstAtLeast(1, 0, n - 1, 5));
    }
}
''', ts=r'''
const a: number[] = [2, 7, 1, 8, 2, 8, 1, 8];
const n = a.length;
const mx: number[] = new Array(4 * n).fill(0);   // maximum of each block

function build(k: number, lo: number, hi: number): void {
  if (lo === hi) { mx[k] = a[lo]; return; }
  const mid = (lo + hi) >> 1;
  build(2 * k, lo, mid);
  build(2 * k + 1, mid + 1, hi);
  mx[k] = Math.max(mx[2 * k], mx[2 * k + 1]);
}

function firstAtLeast(k: number, lo: number, hi: number, x: number): number {   // leftmost a[i] >= x
  if (mx[k] < x) return -1;                      // nothing in this block is big enough: skip it whole
  if (lo === hi) return lo;
  const mid = (lo + hi) >> 1;
  if (mx[2 * k] >= x) return firstAtLeast(2 * k, lo, mid, x);   // the left half has one
  return firstAtLeast(2 * k + 1, mid + 1, hi, x);
}

function setValue(k: number, lo: number, hi: number, i: number, v: number): void {
  if (lo === hi) { mx[k] = v; return; }
  const mid = (lo + hi) >> 1;
  if (i <= mid) setValue(2 * k, lo, mid, i, v); else setValue(2 * k + 1, mid + 1, hi, i, v);
  mx[k] = Math.max(mx[2 * k], mx[2 * k + 1]);
}

build(1, 0, n - 1);
for (const x of [5, 8, 9]) console.log(`first value >= ${x} at index`, firstAtLeast(1, 0, n - 1, x));
setValue(1, 0, n - 1, 1, 0);
console.log("after a[1] = 0, first value >= 5 at index", firstAtLeast(1, 0, n - 1, 5));
''')

# ---------------------------------------------------------------- LeetCode programs
t.code('p_flights', py=r'''
def corp_flight_bookings(bookings, n):
    bit = [0] * (n + 2)

    def add(i, v):
        while i <= n:
            bit[i] += v
            i += i & -i

    for first, last, seats in bookings:         # range add = two point adds on the differences
        add(first, seats)
        add(last + 1, -seats)
    out = []
    for i in range(1, n + 1):                   # the value at i is the prefix sum of differences
        s, j = 0, i
        while j > 0:
            s += bit[j]
            j -= j & -j
        out.append(s)
    return out


print(corp_flight_bookings([[1, 2, 10], [2, 3, 20], [2, 5, 25]], 5))
print(corp_flight_bookings([[1, 2, 10], [2, 2, 15]], 2))
''', js=r'''
function corpFlightBookings(bookings, n) {
  const bit = new Array(n + 2).fill(0);
  const add = (i, v) => { for (; i <= n; i += i & -i) bit[i] += v; };
  for (const [first, last, seats] of bookings) { add(first, seats); add(last + 1, -seats); }   // range add
  const out = [];
  for (let i = 1; i <= n; i++) {                 // the value at i is the prefix sum of differences
    let s = 0;
    for (let j = i; j > 0; j -= j & -j) s += bit[j];
    out.push(s);
  }
  return out;
}

console.log(`[${corpFlightBookings([[1, 2, 10], [2, 3, 20], [2, 5, 25]], 5).join(", ")}]`);
console.log(`[${corpFlightBookings([[1, 2, 10], [2, 2, 15]], 2).join(", ")}]`);
''', java=r'''
import java.util.*;

public class FlightBookings {
    static int[] bit;
    static int n;

    static void add(int i, int v) { for (; i <= n; i += i & -i) bit[i] += v; }

    static int[] corpFlightBookings(int[][] bookings, int size) {
        n = size;
        bit = new int[n + 2];
        for (int[] b : bookings) { add(b[0], b[2]); add(b[1] + 1, -b[2]); }   // range add as two point adds
        int[] out = new int[n];
        for (int i = 1; i <= n; i++) {                 // the value at i is the prefix sum of differences
            int s = 0;
            for (int j = i; j > 0; j -= j & -j) s += bit[j];
            out[i - 1] = s;
        }
        return out;
    }

    public static void main(String[] args) {
        System.out.println(Arrays.toString(corpFlightBookings(new int[][]{{1, 2, 10}, {2, 3, 20}, {2, 5, 25}}, 5)));
        System.out.println(Arrays.toString(corpFlightBookings(new int[][]{{1, 2, 10}, {2, 2, 15}}, 2)));
    }
}
''', ts=r'''
function corpFlightBookings(bookings: number[][], n: number): number[] {
  const bit: number[] = new Array(n + 2).fill(0);
  const add = (i: number, v: number): void => { for (; i <= n; i += i & -i) bit[i] += v; };
  for (const [first, last, seats] of bookings) { add(first, seats); add(last + 1, -seats); }   // range add
  const out: number[] = [];
  for (let i = 1; i <= n; i++) {                 // the value at i is the prefix sum of differences
    let s = 0;
    for (let j = i; j > 0; j -= j & -j) s += bit[j];
    out.push(s);
  }
  return out;
}

console.log(`[${corpFlightBookings([[1, 2, 10], [2, 3, 20], [2, 5, 25]], 5).join(", ")}]`);
console.log(`[${corpFlightBookings([[1, 2, 10], [2, 2, 15]], 2).join(", ")}]`);
''')

t.code('p_teams', py=r'''
def num_teams(rating):
    rank = {v: i + 1 for i, v in enumerate(sorted(rating))}   # ratings are all different
    m = len(rating)
    left, right = [0] * (m + 1), [0] * (m + 1)

    def add(bit, i, v):
        while i <= m:
            bit[i] += v
            i += i & -i

    def count(bit, i):                          # how many stored ranks are <= i
        s = 0
        while i > 0:
            s += bit[i]
            i -= i & -i
        return s

    for v in rating:
        add(right, rank[v], 1)
    teams = 0
    for v in rating:                            # v is the soldier in the middle
        r = rank[v]
        add(right, r, -1)
        less_l, less_r = count(left, r - 1), count(right, r - 1)
        more_l = count(left, m) - count(left, r)
        more_r = count(right, m) - count(right, r)
        teams += less_l * more_r + more_l * less_r   # rising teams plus falling teams
        add(left, r, 1)
    return teams


print(num_teams([2, 5, 3, 4, 1]))
print(num_teams([2, 1, 3]))
print(num_teams([1, 2, 3, 4]))
''', js=r'''
function numTeams(rating) {
  const sorted = [...rating].sort((p, q) => p - q);
  const rank = new Map(sorted.map((v, i) => [v, i + 1]));   // ratings are all different
  const m = rating.length, left = new Array(m + 1).fill(0), right = new Array(m + 1).fill(0);
  const add = (bit, i, v) => { for (; i <= m; i += i & -i) bit[i] += v; };
  const count = (bit, i) => { let s = 0; for (; i > 0; i -= i & -i) s += bit[i]; return s; };   // ranks <= i
  for (const v of rating) add(right, rank.get(v), 1);
  let teams = 0;
  for (const v of rating) {                      // v is the soldier in the middle
    const r = rank.get(v);
    add(right, r, -1);
    const lessL = count(left, r - 1), lessR = count(right, r - 1);
    const moreL = count(left, m) - count(left, r), moreR = count(right, m) - count(right, r);
    teams += lessL * moreR + moreL * lessR;      // rising teams plus falling teams
    add(left, r, 1);
  }
  return teams;
}

console.log(numTeams([2, 5, 3, 4, 1]));
console.log(numTeams([2, 1, 3]));
console.log(numTeams([1, 2, 3, 4]));
''', java=r'''
import java.util.*;

public class CountTeams {
    static int m;

    static void add(int[] bit, int i, int v) { for (; i <= m; i += i & -i) bit[i] += v; }
    static int count(int[] bit, int i) { int s = 0; for (; i > 0; i -= i & -i) s += bit[i]; return s; }   // ranks <= i

    static int numTeams(int[] rating) {
        m = rating.length;
        int[] sorted = rating.clone();
        Arrays.sort(sorted);
        int[] left = new int[m + 1], right = new int[m + 1];
        for (int v : rating) add(right, Arrays.binarySearch(sorted, v) + 1, 1);
        int teams = 0;
        for (int v : rating) {                          // v is the soldier in the middle
            int r = Arrays.binarySearch(sorted, v) + 1;
            add(right, r, -1);
            int lessL = count(left, r - 1), lessR = count(right, r - 1);
            int moreL = count(left, m) - count(left, r), moreR = count(right, m) - count(right, r);
            teams += lessL * moreR + moreL * lessR;     // rising teams plus falling teams
            add(left, r, 1);
        }
        return teams;
    }

    public static void main(String[] args) {
        System.out.println(numTeams(new int[]{2, 5, 3, 4, 1}));
        System.out.println(numTeams(new int[]{2, 1, 3}));
        System.out.println(numTeams(new int[]{1, 2, 3, 4}));
    }
}
''', ts=r'''
function numTeams(rating: number[]): number {
  const sorted = [...rating].sort((p, q) => p - q);
  const rank = new Map<number, number>(sorted.map((v, i) => [v, i + 1]));   // ratings are all different
  const m = rating.length, left: number[] = new Array(m + 1).fill(0), right: number[] = new Array(m + 1).fill(0);
  const add = (bit: number[], i: number, v: number): void => { for (; i <= m; i += i & -i) bit[i] += v; };
  const count = (bit: number[], i: number): number => { let s = 0; for (; i > 0; i -= i & -i) s += bit[i]; return s; };
  for (const v of rating) add(right, rank.get(v)!, 1);
  let teams = 0;
  for (const v of rating) {                      // v is the soldier in the middle
    const r = rank.get(v)!;
    add(right, r, -1);
    const lessL = count(left, r - 1), lessR = count(right, r - 1);
    const moreL = count(left, m) - count(left, r), moreR = count(right, m) - count(right, r);
    teams += lessL * moreR + moreL * lessR;      // rising teams plus falling teams
    add(left, r, 1);
  }
  return teams;
}

console.log(numTeams([2, 5, 3, 4, 1]));
console.log(numTeams([2, 1, 3]));
console.log(numTeams([1, 2, 3, 4]));
''')

t.code('p_smaller', py=r'''
def count_smaller(nums):
    ranks = {v: i + 1 for i, v in enumerate(sorted(set(nums)))}
    m = len(ranks)
    bit = [0] * (m + 1)
    out = [0] * len(nums)
    for idx in range(len(nums) - 1, -1, -1):    # walk from the right, so the tree holds what is to the right
        r = ranks[nums[idx]]
        s, i = 0, r - 1
        while i > 0:                            # how many to the right are strictly smaller
            s += bit[i]
            i -= i & -i
        out[idx] = s
        i = r
        while i <= m:
            bit[i] += 1
            i += i & -i
    return out


print(count_smaller([5, 2, 6, 1]))
print(count_smaller([-1]))
print(count_smaller([-1, -1]))
''', js=r'''
function countSmaller(nums) {
  const vals = [...new Set(nums)].sort((p, q) => p - q);
  const ranks = new Map(vals.map((v, i) => [v, i + 1]));
  const m = vals.length, bit = new Array(m + 1).fill(0), out = new Array(nums.length).fill(0);
  for (let idx = nums.length - 1; idx >= 0; idx--) {   // from the right: the tree holds what is to the right
    const r = ranks.get(nums[idx]);
    let s = 0;
    for (let i = r - 1; i > 0; i -= i & -i) s += bit[i];   // how many to the right are strictly smaller
    out[idx] = s;
    for (let i = r; i <= m; i += i & -i) bit[i]++;
  }
  return out;
}

console.log(`[${countSmaller([5, 2, 6, 1]).join(", ")}]`);
console.log(`[${countSmaller([-1]).join(", ")}]`);
console.log(`[${countSmaller([-1, -1]).join(", ")}]`);
''', java=r'''
import java.util.*;

public class CountSmallerAfterSelf {
    static List<Integer> countSmaller(int[] nums) {
        int[] vals = Arrays.stream(nums).distinct().sorted().toArray();
        int m = vals.length;
        int[] bit = new int[m + 1];
        Integer[] out = new Integer[nums.length];
        for (int idx = nums.length - 1; idx >= 0; idx--) {   // from the right: the tree holds what is right
            int r = Arrays.binarySearch(vals, nums[idx]) + 1, s = 0;
            for (int i = r - 1; i > 0; i -= i & -i) s += bit[i];   // how many to the right are smaller
            out[idx] = s;
            for (int i = r; i <= m; i += i & -i) bit[i]++;
        }
        return Arrays.asList(out);
    }

    public static void main(String[] args) {
        System.out.println(countSmaller(new int[]{5, 2, 6, 1}));
        System.out.println(countSmaller(new int[]{-1}));
        System.out.println(countSmaller(new int[]{-1, -1}));
    }
}
''', ts=r'''
function countSmaller(nums: number[]): number[] {
  const vals = [...new Set(nums)].sort((p, q) => p - q);
  const ranks = new Map<number, number>(vals.map((v, i) => [v, i + 1]));
  const m = vals.length, bit: number[] = new Array(m + 1).fill(0), out: number[] = new Array(nums.length).fill(0);
  for (let idx = nums.length - 1; idx >= 0; idx--) {   // from the right: the tree holds what is to the right
    const r = ranks.get(nums[idx])!;
    let s = 0;
    for (let i = r - 1; i > 0; i -= i & -i) s += bit[i];   // how many to the right are strictly smaller
    out[idx] = s;
    for (let i = r; i <= m; i += i & -i) bit[i]++;
  }
  return out;
}

console.log(`[${countSmaller([5, 2, 6, 1]).join(", ")}]`);
console.log(`[${countSmaller([-1]).join(", ")}]`);
console.log(`[${countSmaller([-1, -1]).join(", ")}]`);
''')

t.code('p_calendar3', py=r'''
class MyCalendarThree:
    """A lazy segment tree that grows nodes only where bookings land, over times 0 .. 10^9."""

    def __init__(self):
        self.mx, self.add, self.left, self.right = [0], [0], [-1], [-1]

    def _kid(self, k, side):
        kids = self.left if side == 0 else self.right
        if kids[k] == -1:                       # create a child the first time it is needed
            kids[k] = len(self.mx)
            for arr, v in ((self.mx, 0), (self.add, 0), (self.left, -1), (self.right, -1)):
                arr.append(v)
        return kids[k]

    def _update(self, k, lo, hi, l, r):
        if r < lo or hi < l:
            return
        if l <= lo and hi <= r:                 # the whole block is booked once more
            self.mx[k] += 1
            self.add[k] += 1
            return
        mid = (lo + hi) // 2
        a, b = self._kid(k, 0), self._kid(k, 1)
        self._update(a, lo, mid, l, r)
        self._update(b, mid + 1, hi, l, r)
        self.mx[k] = self.add[k] + max(self.mx[a], self.mx[b])

    def book(self, start, end):
        self._update(0, 0, 10 ** 9, start, end - 1)
        return self.mx[0]                       # the most bookings that overlap at any moment


c = MyCalendarThree()
print([c.book(s, e) for s, e in [(10, 20), (50, 60), (10, 40), (5, 15), (5, 10), (25, 55)]])
''', js=r'''
class MyCalendarThree {                          // a lazy segment tree that grows only where bookings land
  constructor() { this.mx = [0]; this.add = [0]; this.left = [-1]; this.right = [-1]; }

  kid(k, side) {
    const kids = side === 0 ? this.left : this.right;
    if (kids[k] === -1) {                        // create a child the first time it is needed
      kids[k] = this.mx.length;
      this.mx.push(0); this.add.push(0); this.left.push(-1); this.right.push(-1);
    }
    return kids[k];
  }

  update(k, lo, hi, l, r) {
    if (r < lo || hi < l) return;
    if (l <= lo && hi <= r) { this.mx[k]++; this.add[k]++; return; }   // the whole block is booked again
    const mid = Math.floor((lo + hi) / 2), a = this.kid(k, 0), b = this.kid(k, 1);
    this.update(a, lo, mid, l, r);
    this.update(b, mid + 1, hi, l, r);
    this.mx[k] = this.add[k] + Math.max(this.mx[a], this.mx[b]);
  }

  book(start, end) {
    this.update(0, 0, 1e9, start, end - 1);
    return this.mx[0];                           // the most bookings that overlap at any moment
  }
}

const c = new MyCalendarThree();
console.log(`[${[[10, 20], [50, 60], [10, 40], [5, 15], [5, 10], [25, 55]].map(([s, e]) => c.book(s, e)).join(", ")}]`);
''', java=r'''
import java.util.*;

public class MyCalendarThree {
    // a lazy segment tree that grows nodes only where bookings land, over times 0 .. 10^9
    List<Integer> mx = new ArrayList<>(List.of(0)), add = new ArrayList<>(List.of(0));
    List<Integer> left = new ArrayList<>(List.of(-1)), right = new ArrayList<>(List.of(-1));

    int kid(int k, int side) {
        List<Integer> kids = side == 0 ? left : right;
        if (kids.get(k) == -1) {                         // create a child the first time it is needed
            kids.set(k, mx.size());
            mx.add(0); add.add(0); left.add(-1); right.add(-1);
        }
        return kids.get(k);
    }

    void update(int k, int lo, int hi, int l, int r) {
        if (r < lo || hi < l) return;
        if (l <= lo && hi <= r) { mx.set(k, mx.get(k) + 1); add.set(k, add.get(k) + 1); return; }   // booked again
        int mid = lo + (hi - lo) / 2, a = kid(k, 0), b = kid(k, 1);
        update(a, lo, mid, l, r);
        update(b, mid + 1, hi, l, r);
        mx.set(k, add.get(k) + Math.max(mx.get(a), mx.get(b)));
    }

    int book(int start, int end) {
        update(0, 0, 1_000_000_000, start, end - 1);
        return mx.get(0);                                // the most bookings that overlap at any moment
    }

    public static void main(String[] args) {
        MyCalendarThree c = new MyCalendarThree();
        int[][] bookings = {{10, 20}, {50, 60}, {10, 40}, {5, 15}, {5, 10}, {25, 55}};
        List<Integer> out = new ArrayList<>();
        for (int[] b : bookings) out.add(c.book(b[0], b[1]));
        System.out.println(out);
    }
}
''', ts=r'''
class MyCalendarThree {                          // a lazy segment tree that grows only where bookings land
  mx: number[] = [0];
  add: number[] = [0];
  left: number[] = [-1];
  right: number[] = [-1];

  kid(k: number, side: number): number {
    const kids = side === 0 ? this.left : this.right;
    if (kids[k] === -1) {                        // create a child the first time it is needed
      kids[k] = this.mx.length;
      this.mx.push(0); this.add.push(0); this.left.push(-1); this.right.push(-1);
    }
    return kids[k];
  }

  update(k: number, lo: number, hi: number, l: number, r: number): void {
    if (r < lo || hi < l) return;
    if (l <= lo && hi <= r) { this.mx[k]++; this.add[k]++; return; }   // the whole block is booked again
    const mid = Math.floor((lo + hi) / 2), a = this.kid(k, 0), b = this.kid(k, 1);
    this.update(a, lo, mid, l, r);
    this.update(b, mid + 1, hi, l, r);
    this.mx[k] = this.add[k] + Math.max(this.mx[a], this.mx[b]);
  }

  book(start: number, end: number): number {
    this.update(0, 0, 1e9, start, end - 1);
    return this.mx[0];                           // the most bookings that overlap at any moment
  }
}

const c = new MyCalendarThree();
console.log(`[${[[10, 20], [50, 60], [10, 40], [5, 15], [5, 10], [25, 55]].map(([s, e]) => c.book(s, e)).join(", ")}]`);
''')

t.code('p_instructions', py=r'''
def create_sorted_array(instructions):
    m = max(instructions)
    bit = [0] * (m + 1)

    def count(i):                               # how many inserted values are <= i
        s = 0
        while i > 0:
            s += bit[i]
            i -= i & -i
        return s

    cost = 0
    for placed, x in enumerate(instructions):
        less = count(x - 1)
        greater = placed - count(x)
        cost += min(less, greater)              # insert from the cheaper side
        i = x
        while i <= m:
            bit[i] += 1
            i += i & -i
    return cost % (10 ** 9 + 7)


print(create_sorted_array([1, 5, 6, 2]))
print(create_sorted_array([1, 2, 3, 6, 5, 4]))
print(create_sorted_array([1, 3, 3, 3, 2, 4, 2, 1, 2]))
''', js=r'''
function createSortedArray(instructions) {
  const m = Math.max(...instructions), bit = new Array(m + 1).fill(0);
  const count = i => { let s = 0; for (; i > 0; i -= i & -i) s += bit[i]; return s; };   // inserted values <= i
  let cost = 0;
  instructions.forEach((x, placed) => {
    const less = count(x - 1), greater = placed - count(x);
    cost += Math.min(less, greater);             // insert from the cheaper side
    for (let i = x; i <= m; i += i & -i) bit[i]++;
  });
  return cost % 1000000007;
}

console.log(createSortedArray([1, 5, 6, 2]));
console.log(createSortedArray([1, 2, 3, 6, 5, 4]));
console.log(createSortedArray([1, 3, 3, 3, 2, 4, 2, 1, 2]));
''', java=r'''
public class SortedArrayInstructions {
    static int[] bit;
    static int m;

    static int count(int i) { int s = 0; for (; i > 0; i -= i & -i) s += bit[i]; return s; }   // values <= i

    static int createSortedArray(int[] instructions) {
        m = 0;
        for (int x : instructions) m = Math.max(m, x);
        bit = new int[m + 1];
        long cost = 0;
        for (int placed = 0; placed < instructions.length; placed++) {
            int x = instructions[placed];
            int less = count(x - 1), greater = placed - count(x);
            cost += Math.min(less, greater);              // insert from the cheaper side
            for (int i = x; i <= m; i += i & -i) bit[i]++;
        }
        return (int) (cost % 1_000_000_007);
    }

    public static void main(String[] args) {
        System.out.println(createSortedArray(new int[]{1, 5, 6, 2}));
        System.out.println(createSortedArray(new int[]{1, 2, 3, 6, 5, 4}));
        System.out.println(createSortedArray(new int[]{1, 3, 3, 3, 2, 4, 2, 1, 2}));
    }
}
''', ts=r'''
function createSortedArray(instructions: number[]): number {
  const m = Math.max(...instructions), bit: number[] = new Array(m + 1).fill(0);
  const count = (i: number): number => { let s = 0; for (; i > 0; i -= i & -i) s += bit[i]; return s; };
  let cost = 0;
  instructions.forEach((x, placed) => {
    const less = count(x - 1), greater = placed - count(x);
    cost += Math.min(less, greater);             // insert from the cheaper side
    for (let i = x; i <= m; i += i & -i) bit[i]++;
  });
  return cost % 1000000007;
}

console.log(createSortedArray([1, 5, 6, 2]));
console.log(createSortedArray([1, 2, 3, 6, 5, 4]));
console.log(createSortedArray([1, 3, 3, 3, 2, 4, 2, 1, 2]));
''')

t.code('p_lis2', py=r'''
def length_of_lis(nums, k):
    m = max(nums)
    size = 1
    while size < m + 1:
        size *= 2
    tree = [0] * (2 * size)                     # tree over values: best LIS length ending at each value

    def best(l, r):                             # max over values l .. r - 1
        res = 0
        l += size
        r += size
        while l < r:
            if l & 1:
                res = max(res, tree[l])
                l += 1
            if r & 1:
                r -= 1
                res = max(res, tree[r])
            l //= 2
            r //= 2
        return res

    answer = 0
    for x in nums:
        cur = best(max(0, x - k), x) + 1        # extend the best run ending at a value in [x - k, x - 1]
        answer = max(answer, cur)
        i = x + size
        tree[i] = max(tree[i], cur)
        while i > 1:
            i //= 2
            tree[i] = max(tree[2 * i], tree[2 * i + 1])
    return answer


print(length_of_lis([4, 2, 1, 4, 3, 4, 5, 8, 15], 3))
print(length_of_lis([7, 4, 5, 1, 8, 12, 4, 7], 5))
print(length_of_lis([1, 5], 1))
''', js=r'''
function lengthOfLIS(nums, k) {
  const m = Math.max(...nums);
  let size = 1;
  while (size < m + 1) size *= 2;
  const tree = new Array(2 * size).fill(0);      // tree over values: best length ending at each value
  const best = (l, r) => {                       // max over values l .. r - 1
    let res = 0;
    for (l += size, r += size; l < r; l >>= 1, r >>= 1) {
      if (l & 1) res = Math.max(res, tree[l++]);
      if (r & 1) res = Math.max(res, tree[--r]);
    }
    return res;
  };
  let answer = 0;
  for (const x of nums) {
    const cur = best(Math.max(0, x - k), x) + 1; // extend the best run ending at a value in [x - k, x - 1]
    answer = Math.max(answer, cur);
    let i = x + size;
    tree[i] = Math.max(tree[i], cur);
    while (i > 1) { i >>= 1; tree[i] = Math.max(tree[2 * i], tree[2 * i + 1]); }
  }
  return answer;
}

console.log(lengthOfLIS([4, 2, 1, 4, 3, 4, 5, 8, 15], 3));
console.log(lengthOfLIS([7, 4, 5, 1, 8, 12, 4, 7], 5));
console.log(lengthOfLIS([1, 5], 1));
''', java=r'''
public class LongestIncreasingII {
    static int size;
    static int[] tree;

    static int best(int l, int r) {                    // max over values l .. r - 1
        int res = 0;
        for (l += size, r += size; l < r; l /= 2, r /= 2) {
            if ((l & 1) == 1) res = Math.max(res, tree[l++]);
            if ((r & 1) == 1) res = Math.max(res, tree[--r]);
        }
        return res;
    }

    static int lengthOfLIS(int[] nums, int k) {
        int m = 0;
        for (int x : nums) m = Math.max(m, x);
        size = 1;
        while (size < m + 1) size *= 2;
        tree = new int[2 * size];                      // tree over values: best length ending at each value
        int answer = 0;
        for (int x : nums) {
            int cur = best(Math.max(0, x - k), x) + 1;   // extend the best run ending in [x - k, x - 1]
            answer = Math.max(answer, cur);
            int i = x + size;
            tree[i] = Math.max(tree[i], cur);
            while (i > 1) { i /= 2; tree[i] = Math.max(tree[2 * i], tree[2 * i + 1]); }
        }
        return answer;
    }

    public static void main(String[] args) {
        System.out.println(lengthOfLIS(new int[]{4, 2, 1, 4, 3, 4, 5, 8, 15}, 3));
        System.out.println(lengthOfLIS(new int[]{7, 4, 5, 1, 8, 12, 4, 7}, 5));
        System.out.println(lengthOfLIS(new int[]{1, 5}, 1));
    }
}
''', ts=r'''
function lengthOfLIS(nums: number[], k: number): number {
  const m = Math.max(...nums);
  let size = 1;
  while (size < m + 1) size *= 2;
  const tree: number[] = new Array(2 * size).fill(0);   // best length ending at each value
  const best = (l: number, r: number): number => {      // max over values l .. r - 1
    let res = 0;
    for (l += size, r += size; l < r; l >>= 1, r >>= 1) {
      if (l & 1) res = Math.max(res, tree[l++]);
      if (r & 1) res = Math.max(res, tree[--r]);
    }
    return res;
  };
  let answer = 0;
  for (const x of nums) {
    const cur = best(Math.max(0, x - k), x) + 1; // extend the best run ending at a value in [x - k, x - 1]
    answer = Math.max(answer, cur);
    let i = x + size;
    tree[i] = Math.max(tree[i], cur);
    while (i > 1) { i >>= 1; tree[i] = Math.max(tree[2 * i], tree[2 * i + 1]); }
  }
  return answer;
}

console.log(lengthOfLIS([4, 2, 1, 4, 3, 4, 5, 8, 15], 3));
console.log(lengthOfLIS([7, 4, 5, 1, 8, 12, 4, 7], 5));
console.log(lengthOfLIS([1, 5], 1));
''')

t.code('p_concert', py=r'''
class BookMyShow:
    def __init__(self, n, m):
        self.n, self.m = n, m
        self.size = 1
        while self.size < n:
            self.size *= 2
        self.mx = [0] * (2 * self.size)         # most free seats in any one row of a block
        self.sm = [0] * (2 * self.size)         # total free seats in a block
        for r in range(n):
            self._set(r, m)

    def _set(self, r, free):
        i = r + self.size
        self.mx[i] = self.sm[i] = free
        while i > 1:
            i //= 2
            self.mx[i] = max(self.mx[2 * i], self.mx[2 * i + 1])
            self.sm[i] = self.sm[2 * i] + self.sm[2 * i + 1]

    def _first_row(self, k, max_row):           # first row <= max_row with at least k free seats
        if self.mx[1] < k:
            return -1
        i = 1
        while i < self.size:                    # walk down, preferring the left child
            i = 2 * i if self.mx[2 * i] >= k else 2 * i + 1
        r = i - self.size
        return r if r <= max_row else -1

    def _free_upto(self, max_row):              # free seats in rows 0 .. max_row
        res, l, r = 0, self.size, max_row + 1 + self.size
        while l < r:
            if l & 1:
                res += self.sm[l]
                l += 1
            if r & 1:
                r -= 1
                res += self.sm[r]
            l //= 2
            r //= 2
        return res

    def gather(self, k, max_row):
        r = self._first_row(k, max_row)
        if r == -1:
            return []
        free = self.sm[r + self.size]
        self._set(r, free - k)
        return [r, self.m - free]               # row and the first seat taken

    def scatter(self, k, max_row):
        if self._free_upto(max_row) < k:
            return False
        r = 0
        while k > 0:                            # fill rows from the front
            free = self.sm[r + self.size]
            take = min(free, k)
            if take:
                self._set(r, free - take)
                k -= take
            r += 1
        return True


b = BookMyShow(2, 5)
print(b.gather(4, 0))
print(b.gather(2, 0))
print(str(b.scatter(5, 1)).lower())
print(str(b.scatter(5, 1)).lower())
''', js=r'''
class BookMyShow {
  constructor(n, m) {
    this.m = m;
    this.size = 1;
    while (this.size < n) this.size *= 2;
    this.mx = new Array(2 * this.size).fill(0);  // most free seats in any one row of a block
    this.sm = new Array(2 * this.size).fill(0);  // total free seats in a block
    for (let r = 0; r < n; r++) this.set(r, m);
  }

  set(r, free) {
    let i = r + this.size;
    this.mx[i] = this.sm[i] = free;
    while (i > 1) {
      i >>= 1;
      this.mx[i] = Math.max(this.mx[2 * i], this.mx[2 * i + 1]);
      this.sm[i] = this.sm[2 * i] + this.sm[2 * i + 1];
    }
  }

  firstRow(k, maxRow) {                          // first row <= maxRow with at least k free seats
    if (this.mx[1] < k) return -1;
    let i = 1;
    while (i < this.size) i = this.mx[2 * i] >= k ? 2 * i : 2 * i + 1;   // walk down, left first
    const r = i - this.size;
    return r <= maxRow ? r : -1;
  }

  freeUpto(maxRow) {                             // free seats in rows 0 .. maxRow
    let res = 0;
    for (let l = this.size, r = maxRow + 1 + this.size; l < r; l >>= 1, r >>= 1) {
      if (l & 1) res += this.sm[l++];
      if (r & 1) res += this.sm[--r];
    }
    return res;
  }

  gather(k, maxRow) {
    const r = this.firstRow(k, maxRow);
    if (r === -1) return [];
    const free = this.sm[r + this.size];
    this.set(r, free - k);
    return [r, this.m - free];                   // row and the first seat taken
  }

  scatter(k, maxRow) {
    if (this.freeUpto(maxRow) < k) return false;
    for (let r = 0; k > 0; r++) {                // fill rows from the front
      const free = this.sm[r + this.size], take = Math.min(free, k);
      if (take) { this.set(r, free - take); k -= take; }
    }
    return true;
  }
}

const b = new BookMyShow(2, 5);
console.log(`[${b.gather(4, 0).join(", ")}]`);
console.log(`[${b.gather(2, 0).join(", ")}]`);
console.log(b.scatter(5, 1));
console.log(b.scatter(5, 1));
''', java=r'''
import java.util.*;

public class BookMyShow {
    int m, size;
    int[] mx;                                            // most free seats in any one row of a block
    long[] sm;                                           // total free seats in a block

    BookMyShow(int n, int m) {
        this.m = m;
        size = 1;
        while (size < n) size *= 2;
        mx = new int[2 * size];
        sm = new long[2 * size];
        for (int r = 0; r < n; r++) set(r, m);
    }

    void set(int r, int free) {
        int i = r + size;
        mx[i] = free;
        sm[i] = free;
        while (i > 1) {
            i /= 2;
            mx[i] = Math.max(mx[2 * i], mx[2 * i + 1]);
            sm[i] = sm[2 * i] + sm[2 * i + 1];
        }
    }

    int firstRow(int k, int maxRow) {                    // first row <= maxRow with at least k free seats
        if (mx[1] < k) return -1;
        int i = 1;
        while (i < size) i = mx[2 * i] >= k ? 2 * i : 2 * i + 1;   // walk down, left first
        int r = i - size;
        return r <= maxRow ? r : -1;
    }

    long freeUpto(int maxRow) {                          // free seats in rows 0 .. maxRow
        long res = 0;
        for (int l = size, r = maxRow + 1 + size; l < r; l /= 2, r /= 2) {
            if ((l & 1) == 1) res += sm[l++];
            if ((r & 1) == 1) res += sm[--r];
        }
        return res;
    }

    int[] gather(int k, int maxRow) {
        int r = firstRow(k, maxRow);
        if (r == -1) return new int[0];
        int free = (int) sm[r + size];
        set(r, free - k);
        return new int[]{r, m - free};                   // row and the first seat taken
    }

    boolean scatter(int k, int maxRow) {
        if (freeUpto(maxRow) < k) return false;
        for (int r = 0; k > 0; r++) {                    // fill rows from the front
            int free = (int) sm[r + size], take = Math.min(free, k);
            if (take > 0) { set(r, free - take); k -= take; }
        }
        return true;
    }

    public static void main(String[] args) {
        BookMyShow b = new BookMyShow(2, 5);
        System.out.println(Arrays.toString(b.gather(4, 0)));
        System.out.println(Arrays.toString(b.gather(2, 0)));
        System.out.println(b.scatter(5, 1));
        System.out.println(b.scatter(5, 1));
    }
}
''', ts=r'''
class BookMyShow {
  m: number;
  size = 1;
  mx: number[];                                  // most free seats in any one row of a block
  sm: number[];                                  // total free seats in a block

  constructor(n: number, m: number) {
    this.m = m;
    while (this.size < n) this.size *= 2;
    this.mx = new Array(2 * this.size).fill(0);
    this.sm = new Array(2 * this.size).fill(0);
    for (let r = 0; r < n; r++) this.set(r, m);
  }

  set(r: number, free: number): void {
    let i = r + this.size;
    this.mx[i] = this.sm[i] = free;
    while (i > 1) {
      i >>= 1;
      this.mx[i] = Math.max(this.mx[2 * i], this.mx[2 * i + 1]);
      this.sm[i] = this.sm[2 * i] + this.sm[2 * i + 1];
    }
  }

  firstRow(k: number, maxRow: number): number {  // first row <= maxRow with at least k free seats
    if (this.mx[1] < k) return -1;
    let i = 1;
    while (i < this.size) i = this.mx[2 * i] >= k ? 2 * i : 2 * i + 1;   // walk down, left first
    const r = i - this.size;
    return r <= maxRow ? r : -1;
  }

  freeUpto(maxRow: number): number {             // free seats in rows 0 .. maxRow
    let res = 0;
    for (let l = this.size, r = maxRow + 1 + this.size; l < r; l >>= 1, r >>= 1) {
      if (l & 1) res += this.sm[l++];
      if (r & 1) res += this.sm[--r];
    }
    return res;
  }

  gather(k: number, maxRow: number): number[] {
    const r = this.firstRow(k, maxRow);
    if (r === -1) return [];
    const free = this.sm[r + this.size];
    this.set(r, free - k);
    return [r, this.m - free];                   // row and the first seat taken
  }

  scatter(k: number, maxRow: number): boolean {
    if (this.freeUpto(maxRow) < k) return false;
    for (let r = 0; k > 0; r++) {                // fill rows from the front
      const free = this.sm[r + this.size], take = Math.min(free, k);
      if (take) { this.set(r, free - take); k -= take; }
    }
    return true;
  }
}

const b = new BookMyShow(2, 5);
console.log(`[${b.gather(4, 0).join(", ")}]`);
console.log(`[${b.gather(2, 0).join(", ")}]`);
console.log(b.scatter(5, 1));
console.log(b.scatter(5, 1));
''')

t.code('p_squares', py=r'''
def falling_squares(positions):
    xs = sorted({x for l, s in positions for x in (l, l + s - 1)})   # squeeze the x positions
    idx = {x: i for i, x in enumerate(xs)}
    n = len(xs)
    high = [0] * (4 * n)                        # tallest point in each block
    tag = [0] * (4 * n)                         # pending "set the whole block to this height"

    def push(k):
        if tag[k]:
            for c in (2 * k, 2 * k + 1):
                high[c] = tag[c] = tag[k]
            tag[k] = 0

    def query(k, lo, hi, l, r):
        if r < lo or hi < l:
            return 0
        if l <= lo and hi <= r:
            return high[k]
        push(k)
        mid = (lo + hi) // 2
        return max(query(2 * k, lo, mid, l, r), query(2 * k + 1, mid + 1, hi, l, r))

    def assign(k, lo, hi, l, r, h):
        if r < lo or hi < l:
            return
        if l <= lo and hi <= r:
            high[k] = tag[k] = h
            return
        push(k)
        mid = (lo + hi) // 2
        assign(2 * k, lo, mid, l, r, h)
        assign(2 * k + 1, mid + 1, hi, l, r, h)
        high[k] = max(high[2 * k], high[2 * k + 1])

    out, best = [], 0
    for left, side in positions:
        l, r = idx[left], idx[left + side - 1]
        h = query(1, 0, n - 1, l, r) + side     # it lands on the tallest thing below it
        assign(1, 0, n - 1, l, r, h)
        best = max(best, h)
        out.append(best)
    return out


print(falling_squares([[1, 2], [2, 3], [6, 1]]))
print(falling_squares([[100, 100], [200, 100]]))
''', js=r'''
function fallingSquares(positions) {
  const xs = [...new Set(positions.flatMap(([l, s]) => [l, l + s - 1]))].sort((p, q) => p - q);
  const idx = new Map(xs.map((x, i) => [x, i]));  // squeeze the x positions
  const n = xs.length, high = new Array(4 * n).fill(0), tag = new Array(4 * n).fill(0);
  const push = k => { if (tag[k]) { for (const c of [2 * k, 2 * k + 1]) high[c] = tag[c] = tag[k]; tag[k] = 0; } };
  const query = (k, lo, hi, l, r) => {
    if (r < lo || hi < l) return 0;
    if (l <= lo && hi <= r) return high[k];
    push(k);
    const mid = (lo + hi) >> 1;
    return Math.max(query(2 * k, lo, mid, l, r), query(2 * k + 1, mid + 1, hi, l, r));
  };
  const assign = (k, lo, hi, l, r, h) => {
    if (r < lo || hi < l) return;
    if (l <= lo && hi <= r) { high[k] = tag[k] = h; return; }   // set the whole block, tell the children later
    push(k);
    const mid = (lo + hi) >> 1;
    assign(2 * k, lo, mid, l, r, h);
    assign(2 * k + 1, mid + 1, hi, l, r, h);
    high[k] = Math.max(high[2 * k], high[2 * k + 1]);
  };
  const out = [];
  let best = 0;
  for (const [left, side] of positions) {
    const l = idx.get(left), r = idx.get(left + side - 1);
    const h = query(1, 0, n - 1, l, r) + side;   // it lands on the tallest thing below it
    assign(1, 0, n - 1, l, r, h);
    best = Math.max(best, h);
    out.push(best);
  }
  return out;
}

console.log(`[${fallingSquares([[1, 2], [2, 3], [6, 1]]).join(", ")}]`);
console.log(`[${fallingSquares([[100, 100], [200, 100]]).join(", ")}]`);
''', java=r'''
import java.util.*;

public class FallingSquares {
    static int[] high, tag;

    static void push(int k) {
        if (tag[k] != 0) {
            for (int c : new int[]{2 * k, 2 * k + 1}) { high[c] = tag[k]; tag[c] = tag[k]; }
            tag[k] = 0;
        }
    }

    static int query(int k, int lo, int hi, int l, int r) {
        if (r < lo || hi < l) return 0;
        if (l <= lo && hi <= r) return high[k];
        push(k);
        int mid = (lo + hi) / 2;
        return Math.max(query(2 * k, lo, mid, l, r), query(2 * k + 1, mid + 1, hi, l, r));
    }

    static void assign(int k, int lo, int hi, int l, int r, int h) {
        if (r < lo || hi < l) return;
        if (l <= lo && hi <= r) { high[k] = h; tag[k] = h; return; }   // set it, tell the children later
        push(k);
        int mid = (lo + hi) / 2;
        assign(2 * k, lo, mid, l, r, h);
        assign(2 * k + 1, mid + 1, hi, l, r, h);
        high[k] = Math.max(high[2 * k], high[2 * k + 1]);
    }

    static List<Integer> fallingSquares(int[][] positions) {
        TreeSet<Integer> set = new TreeSet<>();
        for (int[] p : positions) { set.add(p[0]); set.add(p[0] + p[1] - 1); }
        List<Integer> xs = new ArrayList<>(set);               // squeeze the x positions
        int n = xs.size();
        high = new int[4 * n];
        tag = new int[4 * n];
        List<Integer> out = new ArrayList<>();
        int best = 0;
        for (int[] p : positions) {
            int l = Collections.binarySearch(xs, p[0]), r = Collections.binarySearch(xs, p[0] + p[1] - 1);
            int h = query(1, 0, n - 1, l, r) + p[1];           // it lands on the tallest thing below it
            assign(1, 0, n - 1, l, r, h);
            best = Math.max(best, h);
            out.add(best);
        }
        return out;
    }

    public static void main(String[] args) {
        System.out.println(fallingSquares(new int[][]{{1, 2}, {2, 3}, {6, 1}}));
        System.out.println(fallingSquares(new int[][]{{100, 100}, {200, 100}}));
    }
}
''', ts=r'''
function fallingSquares(positions: number[][]): number[] {
  const xs = [...new Set(positions.flatMap(([l, s]) => [l, l + s - 1]))].sort((p, q) => p - q);
  const idx = new Map<number, number>(xs.map((x, i) => [x, i]));   // squeeze the x positions
  const n = xs.length, high: number[] = new Array(4 * n).fill(0), tag: number[] = new Array(4 * n).fill(0);
  const push = (k: number): void => { if (tag[k]) { for (const c of [2 * k, 2 * k + 1]) high[c] = tag[c] = tag[k]; tag[k] = 0; } };
  const query = (k: number, lo: number, hi: number, l: number, r: number): number => {
    if (r < lo || hi < l) return 0;
    if (l <= lo && hi <= r) return high[k];
    push(k);
    const mid = (lo + hi) >> 1;
    return Math.max(query(2 * k, lo, mid, l, r), query(2 * k + 1, mid + 1, hi, l, r));
  };
  const assign = (k: number, lo: number, hi: number, l: number, r: number, h: number): void => {
    if (r < lo || hi < l) return;
    if (l <= lo && hi <= r) { high[k] = tag[k] = h; return; }   // set the whole block, tell children later
    push(k);
    const mid = (lo + hi) >> 1;
    assign(2 * k, lo, mid, l, r, h);
    assign(2 * k + 1, mid + 1, hi, l, r, h);
    high[k] = Math.max(high[2 * k], high[2 * k + 1]);
  };
  const out: number[] = [];
  let best = 0;
  for (const [left, side] of positions) {
    const l = idx.get(left)!, r = idx.get(left + side - 1)!;
    const h = query(1, 0, n - 1, l, r) + side;   // it lands on the tallest thing below it
    assign(1, 0, n - 1, l, r, h);
    best = Math.max(best, h);
    out.push(best);
  }
  return out;
}

console.log(`[${fallingSquares([[1, 2], [2, 3], [6, 1]]).join(", ")}]`);
console.log(`[${fallingSquares([[100, 100], [200, 100]]).join(", ")}]`);
''')

# ---------------------------------------------------------------- practice
t.leet(1109, 'e', 'p_flights', title='Corporate Flight Bookings', url='https://leetcode.com/problems/corporate-flight-bookings/', diff='Medium',
       statement='<p>Flights are numbered 1 to n. Each booking [first, last, seats] reserves seats on every flight from first to last. Return the total seats reserved on each flight.</p>',
       example='bookings = [[1,2,10],[2,3,20],[2,5,25]], n = 5  →  [10, 55, 45, 25, 25]',
       hint='Adding to a whole range is two changes in a difference list.',
       approach='<p>Add seats at position first and subtract them at last + 1 in a Fenwick tree. The total on flight i is then the prefix sum up to i. A plain difference array with one final pass also works here, but the Fenwick version still works if questions and bookings come mixed together.</p>',
       time='O((b + n) log n)', space='O(n)')
t.leet(1395, 'e', 'p_teams', title='Count Number of Teams', url='https://leetcode.com/problems/count-number-of-teams/', diff='Medium',
       statement='<p>Soldiers stand in a line with different ratings. A team is three soldiers i &lt; j &lt; k whose ratings rise or fall all the way. Count the teams.</p>',
       example='[2, 5, 3, 4, 1]  →  3   (2,3,4), (5,4,1), (5,3,1)\n[2, 1, 3]        →  0\n[1, 2, 3, 4]     →  4',
       hint='Fix the middle soldier. Count smaller and bigger ratings on each side.',
       approach='<p>For the middle soldier, rising teams are (smaller on the left) × (bigger on the right) and falling teams are (bigger on the left) × (smaller on the right). Two Fenwick trees over the rating ranks give those four counts in O(log n): one holds the soldiers already passed, the other those still ahead.</p>',
       time='O(n log n)', space='O(n)')
t.leet(315, 'm', 'p_smaller', title='Count of Smaller Numbers After Self', url='https://leetcode.com/problems/count-of-smaller-numbers-after-self/', diff='Hard',
       statement='<p>For every number, count how many numbers to its right are strictly smaller.</p>',
       example='[5, 2, 6, 1]  →  [2, 1, 1, 0]\n[−1]          →  [0]\n[−1, −1]      →  [0, 0]',
       hint='Walk from right to left, and keep a Fenwick tree of the values already seen.',
       approach='<p>Squeeze the values into ranks 1 to m. Walk from the right end. For each number, ask the Fenwick tree how many stored ranks are below its own rank, then add its rank. When you reach a number, the tree holds exactly the numbers to its right.</p>',
       time='O(n log n)', space='O(n)')
t.leet(732, 'm', 'p_calendar3', title='My Calendar III', url='https://leetcode.com/problems/my-calendar-iii/', diff='Hard',
       statement='<p>Bookings [start, end) arrive one by one. After each booking, return the largest number of bookings that overlap at the same moment.</p>',
       example='book(10,20) → 1, book(50,60) → 1, book(10,40) → 2\nbook(5,15) → 3, book(5,10) → 3, book(25,55) → 3',
       hint='Add 1 to the whole range of a booking, and keep the maximum of the whole timeline.',
       approach='<p>This is a range add with a global maximum, so lazy propagation fits. Times go up to 10<sup>9</sup>, so the tree only creates a node the first time a booking reaches it. Each node keeps the add owed to its whole block and the maximum inside it. The root\'s maximum is the answer.</p>',
       time='O(log C) per booking, C = 10<sup>9</sup>', space='O(bookings × log C)')
t.leet(1649, 'h', 'p_instructions', title='Create Sorted Array through Instructions', url='https://leetcode.com/problems/create-sorted-array-through-instructions/', diff='Hard',
       statement='<p>Insert the numbers one by one into a sorted list. Each insert costs the smaller of two counts: numbers already in the list that are strictly smaller, or strictly bigger. Return the total cost modulo 10<sup>9</sup> + 7.</p>',
       example='[1, 5, 6, 2]                 →  1\n[1, 2, 3, 6, 5, 4]           →  3\n[1, 3, 3, 3, 2, 4, 2, 1, 2]  →  4',
       hint='A Fenwick tree over the values counts how many are ≤ x.',
       approach='<p>Before inserting x, less = count(x − 1) and greater = inserted so far − count(x). Add the smaller one, then add 1 at x. Values are at most 10<sup>5</sup>, so the tree can index values directly without squeezing them.</p>',
       time='O(n log m)', space='O(m)')
t.leet(2407, 'h', 'p_lis2', title='Longest Increasing Subsequence II', url='https://leetcode.com/problems/longest-increasing-subsequence-ii/', diff='Hard',
       statement='<p>Find the longest strictly increasing subsequence in which neighbouring values differ by at most k.</p>',
       example='[4, 2, 1, 4, 3, 4, 5, 8, 15], k = 3  →  5   (1, 3, 4, 5, 8)\n[7, 4, 5, 1, 8, 12, 4, 7], k = 5  →  4\n[1, 5], k = 1                     →  1',
       hint='Index a max segment tree by value, not by position.',
       approach='<p>Let best[v] be the longest valid run ending with value v. For a new x, the run can extend any run ending at a value from x − k to x − 1, so ask the tree for the maximum on that value range and add 1. Then raise best[x]. The plain LIS tricks fail here because of the k gap, but a range maximum handles it directly.</p>',
       time='O(n log m)', space='O(m)')
t.leet(2286, 'x', 'p_concert', title='Booking Concert Tickets in Groups', url='https://leetcode.com/problems/booking-concert-tickets-in-groups/', diff='Hard',
       statement='<p>A hall has n rows of m seats. gather(k, maxRow) seats a group of k together in one row, using the lowest row and lowest seats possible, and returns [row, seat] or an empty list. scatter(k, maxRow) seats k people anywhere in rows 0 to maxRow, front rows first, and returns whether it worked.</p>',
       example='n = 2, m = 5\ngather(4, 0)   →  [0, 0]\ngather(2, 0)   →  []\nscatter(5, 1)  →  true\nscatter(5, 1)  →  false',
       hint='Keep two things per block of rows: the most free seats in one row, and the total free seats.',
       approach='<p>gather walks down the tree from the root, always going left if the left block has a row with k free seats, which finds the lowest such row in O(log n). scatter first checks the free total for rows 0 to maxRow, then fills rows from the front. A row that becomes full is never touched again, so scatter is fast over many calls.</p>',
       time='O(log n) per gather, amortized O(log n) per scatter', space='O(n)')
t.leet(699, 'x', 'p_squares', title='Falling Squares', url='https://leetcode.com/problems/falling-squares/', diff='Hard',
       statement='<p>Squares fall one by one onto a line. Square [left, side] covers left to left + side and stops on the floor or on any square below it. After each drop, return the height of the tallest stack.</p>',
       example='[[1,2],[2,3],[6,1]]       →  [2, 5, 5]\n[[100,100],[200,100]]    →  [100, 100]',
       hint='Ask for the highest point under the square, then set that whole stretch to the new height.',
       approach='<p>Squeeze the x positions into indexes. Each drop is a range maximum query followed by a range assignment of the new height. Lazy propagation with an "assign" tag handles both in O(log n). Note that touching only at an edge does not count, which is why each square covers left to left + side − 1.</p>',
       time='O(n log n)', space='O(n)')

# ---------------------------------------------------------------- lessons
PARTS = [
    dict(id='segment-tree', emoji='🌳', title='A segment tree: sums of blocks inside blocks', html='''
<p>A class teacher keeps the total marks of each half of the class, each quarter, each eighth and so on. To find the total of students 2 to 5, she adds a few ready made block totals instead of every single mark. That is a <b>segment tree</b>. Each node holds the answer for a block of the list, its two children hold the two halves, and the leaves hold single values.</p>
<div class="viz" data-viz="pk" data-pk="segq"></div>
<div class="c3" data-k="segtree" data-label="Build, range sum and point update"></div>
<div class="tw"><table class="jt"><tr><th>Structure</th><th>Range question</th><th>Change one value</th></tr>
<tr><td>Plain list</td><td>O(n)</td><td>O(1)</td></tr>
<tr><td>Prefix sums</td><td>O(1)</td><td>O(n)</td></tr>
<tr><td>Segment tree</td><td>O(log n)</td><td>O(log n)</td></tr></table></div>
<div class="tip">The same tree works for minimum, maximum, gcd and many more. You only change the line that joins two children.</div>
'''),
    dict(id='iterative', emoji='🔁', title='The bottom up segment tree in an array of 2n', html='''
<p>A segment tree does not need recursion. Put the n values at positions n to 2n − 1 of an array, and fill each position k below n from its children 2k and 2k + 1. To answer a range, start with two pointers at the leaves and climb. Whenever the left pointer is a right child, take it and step right. Whenever the right pointer would leave a left child out, take it. Then both pointers move up one level.</p>
<div class="viz" data-viz="pk" data-pk="segiter"></div>
<div class="c3" data-k="segiter" data-label="Bottom up range minimum in 2n slots"></div>
<span class="eq">children of k: 2k and 2k + 1 &nbsp;&nbsp; parent of k: ⌊k ÷ 2⌋ &nbsp;&nbsp; leaf of a[i]: n + i</span>
<div class="tip">This version is short, fast and uses exactly 2n slots. The recursive version needs up to 4n slots but is easier to extend with lazy propagation.</div>
'''),
    dict(id='lazy', emoji='😴', title='Lazy propagation: range updates on credit', html='''
<p>Adding 3 to every value from position 1 to 4, one leaf at a time, is slow. <b>Lazy propagation</b> stops at the biggest blocks that fit inside the range, fixes their totals, and writes a note: "my children still owe +3". The note is handed down only when someone later needs to look inside that block. It is like a teacher who tells the class monitor "add 3 marks to everyone in your row" and only checks the details if a parent asks.</p>
<div class="viz" data-viz="pk" data-pk="segl"></div>
<div class="c3" data-k="lazy" data-label="Range add and range sum with lazy notes"></div>
<span class="eq">block total += v × ( block length ) &nbsp;&nbsp; note += v &nbsp;&nbsp; push the note before visiting children</span>
<div class="warn">Push the note down before going into the children, and recompute the parent after coming back. Forgetting either one is the most common lazy segment tree bug.</div>
'''),
    dict(id='fenwick', emoji='🪜', title='Fenwick trees: prefix sums with one bit trick', html='''
<p>A <b>Fenwick tree</b>, also called a binary indexed tree, does prefix sums and point updates in O(log n) with a single array and two tiny loops. Box i covers the last <b>lowbit(i)</b> positions ending at i, where lowbit(i) = i &amp; −i is the lowest set bit of i. Reading a prefix drops the lowest bit each step. Updating adds the lowest bit each step.</p>
<div class="viz" data-viz="pk" data-pk="fen"></div>
<div class="c3" data-k="fenwick" data-label="Fenwick prefix sums and updates"></div>
<div class="tw"><table class="jt"><tr><th>i</th><th>binary</th><th>lowbit</th><th>box i covers</th></tr>
<tr><td>6</td><td>110</td><td>2</td><td>positions 5 to 6</td></tr>
<tr><td>7</td><td>111</td><td>1</td><td>position 7</td></tr>
<tr><td>8</td><td>1000</td><td>8</td><td>positions 1 to 8</td></tr></table></div>
<div class="exam">Peter Fenwick published the structure in 1994. Adding at both ends of a difference list turns it into "range add, point read", which is how LeetCode 1109 is solved here.</div>
'''),
    dict(id='counting', emoji='🧮', title='Counting with a Fenwick tree: inversions and ranks', html='''
<p>A Fenwick tree over <b>values</b> instead of positions becomes a counter. Walk the list from left to right, and for each value ask "how many values seen so far are at most x?". Everything else seen so far is bigger than x, and each of those makes an <b>inversion</b>, a pair that is out of order. When values are huge, squeeze them first into ranks 1 to m, which is called coordinate compression.</p>
<div class="viz" data-viz="pk" data-pk="inv"></div>
<div class="c3" data-k="inversions" data-label="Inversions with coordinate compression"></div>
<div class="tip">Inversions measure how unsorted a list is. Music apps and search engines use the same count, as Kendall tau distance, to compare two rankings.</div>
'''),
    dict(id='descend', emoji='🧗', title='Walking down the tree to find a position', html='''
<p>A max segment tree can answer more than "what is the maximum?". To find the <b>first</b> position with a value of at least x, start at the root. If the left child\'s maximum is at least x, the answer must be on the left, so go left. Otherwise go right. One walk from root to leaf, O(log n), and every skipped block is skipped as a whole.</p>
<div class="viz" data-viz="pk" data-pk="desc"></div>
<div class="c3" data-k="descend" data-label="First value of at least x"></div>
<div class="exam">This walk finds the first row with enough free seats in LeetCode 2286, the k-th smallest value in a counting tree, and the first free slot in a memory allocator.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay. They move from a simple Fenwick tree to lazy trees that grow on demand.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Tool</th></tr>
<tr><td><a href="#lc1109">1109. Corporate Flight Bookings</a></td><td>Easy</td><td>Fenwick on differences</td></tr>
<tr><td><a href="#lc1395">1395. Count Number of Teams</a></td><td>Easy</td><td>two Fenwick trees</td></tr>
<tr><td><a href="#lc315">315. Count of Smaller Numbers After Self</a></td><td>Medium</td><td>Fenwick over ranks</td></tr>
<tr><td><a href="#lc732">732. My Calendar III</a></td><td>Medium</td><td>lazy tree grown on demand</td></tr>
<tr><td><a href="#lc1649">1649. Create Sorted Array through Instructions</a></td><td>Hard</td><td>Fenwick counting</td></tr>
<tr><td><a href="#lc2407">2407. Longest Increasing Subsequence II</a></td><td>Hard</td><td>max tree over values</td></tr>
<tr><td><a href="#lc2286">2286. Booking Concert Tickets in Groups</a></td><td>Expert</td><td>walk down the tree</td></tr>
<tr><td><a href="#lc699">699. Falling Squares</a></td><td>Expert</td><td>lazy range assignment</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const pick = a => a[Math.floor(Math.random() * a.length)];
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));

  /* draw a segment tree over 8 values: node k covers [lo, hi], positions laid out by level */
  const segGraph = (vals, label, ncls = {}, tags = {}, w = 520) => {
    const nodes = [], edges = [];
    const walk = (k, lo, hi, d) => {
      const x = Math.round(30 + ((lo + hi) / 2) * (w - 60) / 7), y = 24 + d * 54;
      nodes.push([k, x, y, vals[k] === undefined ? '' : vals[k]]);
      if (lo === hi) return;
      const mid = (lo + hi) >> 1;
      edges.push([k, 2 * k], [k, 2 * k + 1]);
      walk(2 * k, lo, mid, d + 1); walk(2 * k + 1, mid + 1, hi, d + 1);
    };
    walk(1, 0, 7, 0);
    return { t: 'graph', label, w, h: 24 + 3 * 54 + 34, nodes, edges, ncls, tag: tags, r: 17 };
  };
  const span = {};
  (function sp(k, lo, hi) { span[k] = [lo, hi]; if (lo < hi) { const m = (lo + hi) >> 1; sp(2 * k, lo, m); sp(2 * k + 1, m + 1, hi); } })(1, 0, 7);
  const rangeTags = () => Object.fromEntries(Object.entries(span).map(([k, [lo, hi]]) => [k, lo === hi ? 'a' + lo : lo + '-' + hi]));

  /* ---------- range sum on a recursive segment tree ---------- */
  D.segq = el => PK.widget(el, {
    title: 'Answer a range with a few ready made blocks', sub: 'Each node holds the sum of the block written under it. A query takes a node whole when its block fits inside the range, and skips it when it is outside.',
    inputs: [{ k: 'l', label: 'From', type: 'num', val: 2, min: 0, max: 7, w: 60 }, { k: 'r', label: 'To', type: 'num', val: 5, min: 0, max: 7, w: 60 }],
    random: () => { const l = rnd(0, 6); return { l, r: rnd(l, 7) }; },
    check: v => Number.isInteger(v.l) && Number.isInteger(v.r) && v.l >= 0 && v.r <= 7 && v.l <= v.r ? '' : 'Pick 0 ≤ from ≤ to ≤ 7.',
    frames: ({ l, r }) => {
      const a = [5, 3, 8, 6, 1, 4, 7, 2], T = {}, F = [];
      const build = (k, lo, hi) => { if (lo === hi) return (T[k] = a[lo]); const m = (lo + hi) >> 1; return (T[k] = build(2 * k, lo, m) + build(2 * k + 1, m + 1, hi)); };
      build(1, 0, 7);
      const tags = rangeTags(), cls = {};
      const pic = () => [segGraph(T, 'Sum tree over a = 5 3 8 6 1 4 7 2', Object.assign({}, cls), tags), { t: 'row', label: 'a', cells: a, cls: Object.fromEntries(a.map((_, i) => [i, i >= l && i <= r ? 'sel' : ''])) }];
      F.push({ mood: 'think', msg: `Find the sum of a[${l}..${r}]. Start at the root, which covers 0 to 7.`, vars: { total: 0 }, layers: pic() });
      let total = 0, visits = 0;
      const q = (k, lo, hi) => {
        visits++;
        if (r < lo || hi < l) { cls[k] = 'done'; F.push({ mood: 'look', msg: `Block ${lo}-${hi} is outside the range. Skip it.`, vars: { total, visited: visits }, layers: pic() }); return; }
        if (l <= lo && hi <= r) { total += T[k]; cls[k] = 'yes'; F.push({ mood: 'happy', msg: `Block ${lo}-${hi} fits inside. Take its sum ${T[k]} in one go.`, vars: { total, visited: visits }, layers: pic() }); return; }
        cls[k] = 'look';
        F.push({ mood: 'work', msg: `Block ${lo}-${hi} only partly overlaps. Look at both halves.`, vars: { total, visited: visits }, layers: pic() });
        const m = (lo + hi) >> 1; q(2 * k, lo, m); q(2 * k + 1, m + 1, hi);
      };
      q(1, 0, 7);
      F.push({ mood: 'wow', fx: 'rain', msg: `Sum = <b>${total}</b>, from ${Object.values(cls).filter(c => c === 'yes').length} ready made block${Object.values(cls).filter(c => c === 'yes').length === 1 ? '' : 's'} and ${visits} visits. Any range needs at most about 4 log n visits.`, vars: { total, visited: visits }, layers: pic() });
      return F;
    }
  });

  /* ---------- bottom up tree ---------- */
  D.segiter = el => PK.widget(el, {
    title: 'Two pointers climbing from the leaves', sub: 'Leaves sit at slots 8 to 15. Range [l, r) is answered by moving l and r up one level at a time, taking a node whenever a pointer is on the wrong side.',
    inputs: [{ k: 'l', label: 'From', type: 'num', val: 1, min: 0, max: 7, w: 60 }, { k: 'r', label: 'To (included)', type: 'num', val: 5, min: 0, max: 7, w: 60 }],
    random: () => { const l = rnd(0, 6); return { l, r: rnd(l, 7) }; },
    check: v => Number.isInteger(v.l) && Number.isInteger(v.r) && v.l >= 0 && v.r <= 7 && v.l <= v.r ? '' : 'Pick 0 ≤ from ≤ to ≤ 7.',
    frames: ({ l, r }) => {
      const a = [5, 3, 8, 6, 1, 4, 7, 2], n = 8, T = new Array(n).fill('').concat(a), F = [];
      for (let k = n - 1; k > 0; k--) T[k] = Math.min(T[2 * k], T[2 * k + 1]);
      const cells = T.slice(1), taken = {};
      const pic = (L, R) => [{ t: 'row', label: 'tree slots 1 to 15 (min of each block)', cells, small: true, base: 1, cls: Object.assign({}, taken, L < R ? { [L - 1]: 'look', [R - 1]: 'piv' } : {}), ptr: L < R ? { [L - 1]: 'l', [R - 1]: (L === R ? 'l ' : '') + 'r' } : {} }];
      let L = l + n, R = r + 1 + n, best = Infinity;
      F.push({ mood: 'think', msg: `Minimum of a[${l}..${r}]. Put l at slot ${L} and r one past the end, at slot ${R}.`, vars: { best: '∞' }, layers: pic(L, R) });
      while (L < R) {
        const notes = [];
        if (L & 1) { best = Math.min(best, T[L]); taken[L - 1] = 'yes'; notes.push(`slot ${L} is a right child: take ${T[L]} and move l right`); L++; }
        if (R & 1) { R--; best = Math.min(best, T[R]); taken[R - 1] = 'yes'; notes.push(`slot ${R + 1} is a right child: take its neighbour ${T[R]}`); }
        F.push({ mood: notes.length ? 'happy' : 'look', msg: notes.length ? notes.join(', and ') + '.' : 'Both pointers are left children. Take nothing.', vars: { best: best === Infinity ? '∞' : best }, layers: pic(L, R) });
        L >>= 1; R >>= 1;
        if (L < R) F.push({ mood: 'work', msg: `Climb one level: l = ${L}, r = ${R}.`, vars: { best: best === Infinity ? '∞' : best }, layers: pic(L, R) });
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `The pointers met. Minimum = <b>${best}</b>, from the green slots only.`, vars: { best }, layers: pic(0, 0) });
      return F;
    }
  });

  /* ---------- lazy propagation ---------- */
  D.segl = el => PK.widget(el, {
    title: 'Add to a range, settle the details later', sub: 'Numbers in the nodes are block sums. A note "+v" means the children of that block still owe v each.',
    inputs: [{ k: 'l', label: 'Add to', type: 'num', val: 1, min: 0, max: 7, w: 60 }, { k: 'r', label: 'through', type: 'num', val: 4, min: 0, max: 7, w: 60 }, { k: 'v', label: 'value', type: 'num', val: 3, min: 1, max: 9, w: 60 },
             { k: 'q', label: 'Then ask', type: 'seg', val: '3', opts: [['3', 'sum 3..3'], ['all', 'sum 0..7'], ['5', 'sum 5..6']] }],
    random: () => { const l = rnd(0, 6); return { l, r: rnd(l, 7), v: rnd(1, 9) }; },
    check: v => Number.isInteger(v.l) && Number.isInteger(v.r) && v.l >= 0 && v.r <= 7 && v.l <= v.r && Number.isInteger(v.v) && v.v >= 1 && v.v <= 9 ? '' : 'Pick 0 ≤ from ≤ to ≤ 7 and a value from 1 to 9.',
    frames: ({ l, r, v, q }) => {
      const T = {}, P = {}, F = [];
      Object.keys(span).forEach(k => { T[k] = 0; P[k] = 0; });
      const tags = () => Object.fromEntries(Object.entries(span).map(([k, [lo, hi]]) => [k, (lo === hi ? 'a' + lo : lo + '-' + hi) + (P[k] ? ' +' + P[k] : '')]));
      const pic = cls => [segGraph(T, 'Sum tree, all zeros at the start', cls, tags())];
      F.push({ mood: 'think', msg: `Add ${v} to every position from ${l} to ${r}.`, vars: {}, layers: pic({}) });
      const touched = {};
      const add = (k, lo, hi) => {
        if (r < lo || hi < l) return;
        if (l <= lo && hi <= r) { T[k] += v * (hi - lo + 1); P[k] += v; touched[k] = 'yes'; F.push({ mood: 'happy', msg: `Block ${lo}-${hi} is inside: its sum grows by ${v} × ${hi - lo + 1} = ${v * (hi - lo + 1)}. Leave a note +${v} and stop here.`, vars: {}, layers: pic(Object.assign({}, touched)) }); return; }
        const m = (lo + hi) >> 1; add(2 * k, lo, m); add(2 * k + 1, m + 1, hi);
        T[k] = T[2 * k] + T[2 * k + 1]; touched[k] = 'look';
        F.push({ mood: 'work', msg: `Back at block ${lo}-${hi}: recompute its sum from its children, ${T[k]}.`, vars: {}, layers: pic(Object.assign({}, touched)) });
      };
      add(1, 0, 7);
      const [ql, qr] = q === 'all' ? [0, 7] : q === '3' ? [3, 3] : [5, 6];
      let total = 0;
      const cls = {};
      const push = (k, lo, hi) => { if (!P[k]) return; const m = (lo + hi) >> 1; [[2 * k, m - lo + 1], [2 * k + 1, hi - m]].forEach(([c, s]) => { T[c] += P[k] * s; P[c] += P[k]; cls[c] = 'mv'; }); F.push({ mood: 'work', msg: `To look inside block ${lo}-${hi}, first push its note +${P[k]} down to both children.`, vars: { sum: total }, layers: pic(Object.assign({}, cls, { [k]: 'piv' })) }); P[k] = 0; };
      const qq = (k, lo, hi) => {
        if (qr < lo || hi < ql) return;
        if (ql <= lo && hi <= qr) { total += T[k]; cls[k] = 'win'; F.push({ mood: 'happy', msg: `Block ${lo}-${hi} fits the question: take ${T[k]}.`, vars: { sum: total }, layers: pic(Object.assign({}, cls)) }); return; }
        push(k, lo, hi);
        const m = (lo + hi) >> 1; qq(2 * k, lo, m); qq(2 * k + 1, m + 1, hi);
      };
      F.push({ mood: 'think', msg: `Now ask for the sum of ${ql}..${qr}.`, vars: { sum: 0 }, layers: pic({}) });
      qq(1, 0, 7);
      const truth = Array.from({ length: 8 }, (_, i) => (i >= l && i <= r ? v : 0)).slice(ql, qr + 1).reduce((s, x) => s + x, 0);
      F.push({ mood: 'wow', fx: 'rain', msg: `Sum of ${ql}..${qr} = <b>${total}</b> (checking by hand gives ${truth}). Notes were pushed down only where the question needed them.`, vars: { sum: total }, layers: pic(cls) });
      return F;
    }
  });

  /* ---------- Fenwick tree ---------- */
  D.fen = el => PK.widget(el, {
    title: 'Drop the lowest bit to read, add it to update', sub: 'Box i holds the sum of the last lowbit(i) positions ending at i. Positions 1 to 8 hold 3, 2, −1, 6, 5, 4, −3, 3.',
    inputs: [{ k: 'i', label: 'Position', type: 'num', val: 7, min: 1, max: 8, w: 60 }, { k: 'm', label: 'Do', type: 'seg', val: 'read', opts: [['read', 'prefix sum 1..i'], ['add', 'add 10 at i']] }],
    random: () => ({ i: rnd(1, 8) }),
    check: v => Number.isInteger(v.i) && v.i >= 1 && v.i <= 8 ? '' : 'Pick a position from 1 to 8.',
    frames: ({ i, m }) => {
      const a = [3, 2, -1, 6, 5, 4, -3, 3], n = 8, bit = new Array(n + 1).fill(0), F = [];
      for (let k = 1; k <= n; k++) for (let j = k; j <= n; j += j & -j) bit[j] += a[k - 1];
      const cover = j => `${j - (j & -j) + 1}..${j}`;
      const pic = (cls = {}) => [
        { t: 'row', label: 'values a[1..8]', cells: a, base: 1 },
        { t: 'row', label: 'Fenwick boxes, with the positions each one covers', cells: bit.slice(1), base: 1, cls, tag: Object.fromEntries(bit.slice(1).map((_, k) => [k, cover(k + 1)])) },
      ];
      F.push({ mood: 'think', msg: 'Every box covers a block that ends at its own number. The block length is the lowest set bit of the number.', vars: {}, layers: pic() });
      const cls = {};
      if (m === 'read') {
        let s = 0;
        for (let j = i; j > 0; j -= j & -j) {
          s += bit[j]; cls[j - 1] = 'yes';
          F.push({ mood: 'work', msg: `i = ${j} = ${j.toString(2)} in binary. Box ${j} covers ${cover(j)}: add ${bit[j]}. Then drop the lowest bit: ${j} − ${j & -j} = ${j - (j & -j)}.`, vars: { sum: s }, layers: pic(Object.assign({}, cls)) });
        }
        F.push({ mood: 'wow', fx: 'rain', msg: `Sum of positions 1..${i} = <b>${s}</b>, from ${Object.keys(cls).length} box${Object.keys(cls).length === 1 ? '' : 'es'}. Never more than log₂ n + 1.`, vars: { sum: s }, layers: pic(cls) });
      } else {
        for (let j = i; j <= n; j += j & -j) {
          bit[j] += 10; cls[j - 1] = 'mv';
          F.push({ mood: 'work', msg: `Box ${j} covers ${cover(j)}, which includes ${i}: add 10. Next box: ${j} + ${j & -j} = ${j + (j & -j)}.`, vars: { box: j }, layers: pic(Object.assign({}, cls)) });
        }
        F.push({ mood: 'wow', fx: 'rain', msg: `Done: ${Object.keys(cls).length} box${Object.keys(cls).length === 1 ? '' : 'es'} changed. Every box whose block contains position ${i} got the +10, and no other.`, vars: {}, layers: pic(cls) });
      }
      return F;
    }
  });

  /* ---------- inversions ---------- */
  D.inv = el => PK.widget(el, {
    title: 'Count pairs that are out of order', sub: 'Walk left to right. Before adding x, ask how many seen values are at most x. Every other seen value is bigger, and each one is an inversion.',
    inputs: [{ k: 'a', label: 'List', type: 'list', val: '3, 1, 4, 1, 5, 2', w: 180 }],
    random: () => ({ a: Array.from({ length: rnd(5, 8) }, () => rnd(1, 9)) }),
    check: v => { const a = PK.parseList(v.a); return a && a.length >= 2 && a.length <= 9 && a.every(x => Number.isInteger(x) && x >= 0 && x <= 99) ? '' : 'Type 2 to 9 whole numbers from 0 to 99.'; },
    frames: ({ a }) => {
      a = PK.parseList(a);
      const vals = [...new Set(a)].sort((p, q) => p - q), rank = new Map(vals.map((v, i) => [v, i + 1])), m = vals.length, cnt = new Array(m).fill(0), F = [];
      const pic = (i, cls = {}) => [
        { t: 'row', label: 'the list', cells: a, cls: Object.fromEntries(a.map((_, k) => [k, k < i ? 'done' : k === i ? 'cur' : ''])) },
        { t: 'bars', label: `how many of each value were seen (values squeezed to ranks 1 to ${m}: ${vals.join(', ')})`, vals: cnt.slice(), cls, max: Math.max(2, ...cnt) },
      ];
      F.push({ mood: 'think', msg: `The values ${vals.join(', ')} get ranks 1 to ${m}. A Fenwick tree counts how many of each rank were seen.`, vars: { inversions: 0 }, layers: pic(-1) });
      let inv = 0;
      a.forEach((x, i) => {
        const r = rank.get(x), le = cnt.slice(0, r).reduce((s, c) => s + c, 0), bigger = i - le;
        inv += bigger;
        const cls = Object.fromEntries(cnt.map((_, k) => [k, k < r ? 'look' : cnt[k] ? 'no' : '']));
        F.push({ mood: bigger ? 'happy' : 'look', msg: `${x}: of the ${i} values seen, ${le} are at most ${x}, so ${bigger} ${bigger === 1 ? 'is' : 'are'} bigger and sit${bigger === 1 ? 's' : ''} before it. +${bigger}.`, vars: { inversions: inv }, layers: pic(i, cls) });
        cnt[r - 1]++;
      });
      F.push({ mood: 'wow', fx: 'rain', msg: `<b>${inv}</b> inversion${inv === 1 ? '' : 's'}. ${inv === 0 ? 'The list is already sorted.' : `A list of ${a.length} can have at most ${a.length * (a.length - 1) / 2}.`}`, vars: { inversions: inv }, layers: pic(a.length) });
      return F;
    }
  });

  /* ---------- walking down a max tree ---------- */
  D.desc = el => PK.widget(el, {
    title: 'Find the first value of at least x', sub: 'Nodes hold the maximum of their block. If the left child is big enough go left, otherwise go right.',
    inputs: [{ k: 'x', label: 'x', type: 'num', val: 8, min: 0, max: 12, w: 60 }],
    random: () => ({ x: rnd(1, 10) }),
    check: v => Number.isInteger(v.x) && v.x >= 0 && v.x <= 12 ? '' : 'Pick a whole number from 0 to 12.',
    frames: ({ x }) => {
      const a = [2, 7, 1, 8, 2, 8, 1, 8], T = {}, F = [];
      const build = (k, lo, hi) => { if (lo === hi) return (T[k] = a[lo]); const m = (lo + hi) >> 1; return (T[k] = Math.max(build(2 * k, lo, m), build(2 * k + 1, m + 1, hi))); };
      build(1, 0, 7);
      const tags = rangeTags(), cls = {};
      const pic = () => [segGraph(T, 'Max tree over a = 2 7 1 8 2 8 1 8', Object.assign({}, cls), tags)];
      if (T[1] < x) { F.push({ mood: 'sad', fx: 'shake', msg: `The root says the biggest value is ${T[1]}, below ${x}. No such position, answer −1, after looking at one node.`, vars: {}, layers: pic() }); return F; }
      let k = 1, lo = 0, hi = 7;
      cls[1] = 'look';
      F.push({ mood: 'think', msg: `The root maximum ${T[1]} is at least ${x}, so an answer exists. Walk down.`, vars: { node: '0-7' }, layers: pic() });
      while (lo < hi) {
        const m = (lo + hi) >> 1;
        if (T[2 * k] >= x) { cls[2 * k + 1] = 'done'; k = 2 * k; hi = m; F.push({ mood: 'work', msg: `Left block ${lo}-${hi} has maximum ${T[k]} ≥ ${x}. Go left.`, vars: { node: lo + '-' + hi }, layers: (cls[k] = 'look', pic()) }); }
        else { cls[2 * k] = 'done'; k = 2 * k + 1; lo = m + 1; F.push({ mood: 'work', msg: `Left block has maximum ${T[2 * (k >> 1)]} < ${x}, skip it whole. Go right to ${lo}-${hi}.`, vars: { node: lo + '-' + hi }, layers: (cls[k] = 'look', pic()) }); }
      }
      cls[k] = 'win';
      F.push({ mood: 'wow', fx: 'rain', msg: `Reached a leaf: the first value of at least ${x} is a[${lo}] = <b>${a[lo]}</b>, found in one walk from the root.`, vars: { index: lo }, layers: pic() });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Answer range questions and change values, both in O(log n)',
    'panels': [
        {'s': [['e', '🌳'], ['t', 'blocks', {'b': 1}]], 'h': 'Segment tree', 't': 'Halves inside halves.', 'more': 'Any joinable answer.'},
        {'s': [['e', '😴'], ['t', '+v note', {'b': 1}]], 'h': 'Lazy', 't': 'Range updates on credit.', 'more': 'Push before you look.'},
        {'s': [['e', '🪜'], ['t', 'i & −i', {'b': 1}]], 'h': 'Fenwick', 't': 'Prefix sums, two loops.', 'more': 'Tiny and fast.'},
        {'s': [['e', '🧗'], ['t', 'go left?', {'b': 1}]], 'h': 'Walk down', 't': 'First position that fits.', 'more': 'One root to leaf walk.'},
    ],
    'remember': 'Split the list into blocks inside blocks, keep one answer per block, and any range becomes a handful of blocks. Lazy notes make range updates just as cheap.',
}

REAL = [
    ['📈', 'Stock charts and dashboards', 'Charting tools ask for the highest and lowest price in any time window, and update the latest price all day long.'],
    ['🎮', 'Game leaderboards', 'A Fenwick tree over scores tells a player their rank, "how many scored more than me", right after every new score.'],
    ['🎟️', 'Ticket booking', 'Seat booking systems find the first row with enough free seats by walking down a tree of block maximums, as in LeetCode 2286.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to segment trees and Fenwick trees. They answer questions about any range of a list, such as a sum or a minimum, and still let values change, all in log n time. You will build a segment tree, write the short bottom up version, add lazy notes for range updates, learn the Fenwick bit trick, count inversions and walk down a tree to find a position.'},
    {'id': 'segment-tree', 'h': 'Segment tree', 'en': 'A segment tree keeps the answer for blocks inside blocks: the whole list, its two halves, their halves and so on down to single values. A range question takes whole blocks that fit inside the range and skips blocks outside it, so it visits only about four log n nodes.'},
    {'id': 'iterative', 'h': 'Bottom up', 'en': 'The bottom up segment tree stores the leaves at positions n to two n minus one, and each parent k from children two k and two k plus one. A range is answered by two pointers that climb from the leaves, taking a node whenever a pointer is on the wrong side.'},
    {'id': 'lazy', 'h': 'Lazy propagation', 'en': 'Lazy propagation handles range updates. Stop at the biggest blocks inside the range, fix their totals, and leave a note that the children still owe the update. Push that note down only when a later question needs to look inside the block.'},
    {'id': 'fenwick', 'h': 'Fenwick tree', 'en': 'A Fenwick tree keeps one array of boxes. Box i covers the last lowest bit of i positions ending at i. To read a prefix sum, keep dropping the lowest bit. To update, keep adding the lowest bit. Both take log n steps.'},
    {'id': 'counting', 'h': 'Counting', 'en': 'Built over values instead of positions, a Fenwick tree counts how many seen values are at most x. Walking left to right, every seen value bigger than x makes an inversion. Huge values are first squeezed into small ranks.'},
    {'id': 'descend', 'h': 'Walking down', 'en': 'To find the first value of at least x in a max segment tree, start at the root. If the left child\'s maximum is big enough, go left, otherwise go right. One walk to a leaf finds the answer in log n steps.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode problems, from flight bookings to falling squares. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every solution line by line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. For each problem, decide what each block should remember, whether updates touch one value or a whole range, and whether the tree should be over positions or over values. Open the hint if you are stuck.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'What does a node of a sum segment tree hold?', 'o': ['One value of the list', 'The sum of the block of the list it covers', 'The index of the maximum', 'The number of children'], 'a': 1, 'hint': 'Blocks inside blocks.', 'why': 'Every node stores the answer for its block, built from its two children.'},
    {'lv': 'e', 'q': 'How long does a range sum take on a segment tree?', 'o': ['O(1)', 'O(log n)', 'O(n)', 'O(n log n)'], 'a': 1, 'hint': 'Only a few blocks per level.', 'why': 'At most about two blocks are taken per level, and there are log n levels.'},
    {'lv': 'e', 'q': 'In the bottom up tree for n values, where does a[i] live?', 'o': ['At slot i', 'At slot n + i', 'At slot 2i', 'At slot i ÷ 2'], 'a': 1, 'hint': 'Leaves fill the second half.', 'why': 'Slots n to 2n − 1 hold the leaves, so a[i] is at n + i.'},
    {'lv': 'e', 'q': 'What is lowbit(12)?', 'o': ['1', '4', '8', '12'], 'a': 1, 'hint': '12 = 1100 in binary.', 'why': 'The lowest set bit of 1100 is the 4s bit, so 12 & −12 = 4.'},
    {'lv': 'm', 'q': 'What does a lazy note on a node mean?', 'o': ['The node is empty', 'The node\'s children still owe an update that the node already counted', 'The node must be deleted', 'Nothing important'], 'a': 1, 'hint': 'An update on credit.', 'why': 'The node\'s own total is correct, but the change has not yet been passed down to its children.'},
    {'lv': 'm', 'q': 'Fenwick prefix sum of 1..6 reads which boxes?', 'o': ['6 and 4', '6, 5 and 4', '6 only', '1 to 6'], 'a': 0, 'hint': 'Drop the lowest bit: 6 = 110.', 'why': 'Box 6 covers 5..6, then 6 − 2 = 4 and box 4 covers 1..4, then 4 − 4 = 0.'},
    {'lv': 'm', 'q': 'Fenwick update at position 3 in a tree of 8 touches which boxes?', 'o': ['3 only', '3, 4 and 8', '1, 2 and 3', '3 and 6'], 'a': 1, 'hint': 'Add the lowest bit: 3 = 011.', 'why': '3 + 1 = 4, 4 + 4 = 8, and 8 + 8 is past the end.'},
    {'lv': 'm', 'q': 'Why squeeze values into ranks before using a Fenwick tree over values?', 'o': ['To sort the answer', 'Values can be huge or negative, ranks are small and start at 1', 'Fenwick trees need even numbers', 'It is not needed'], 'a': 1, 'hint': 'The tree needs one box per possible value.', 'why': 'Coordinate compression keeps the tree size equal to the number of distinct values.'},
    {'lv': 'h', 'q': 'How many inversions does [3, 1, 2] have?', 'o': ['1', '2', '3', '0'], 'a': 1, 'hint': 'Pairs where the bigger one comes first.', 'why': '(3, 1) and (3, 2) are out of order, and (1, 2) is fine.'},
    {'lv': 'h', 'q': 'Lazy segment tree: what must happen before visiting a node\'s children?', 'o': ['Delete the node', 'Push the node\'s note down to them', 'Sort them', 'Nothing'], 'a': 1, 'hint': 'Otherwise the children would be out of date.', 'why': 'The children may not include the pending update yet, so it must be handed down first.'},
    {'lv': 'h', 'q': 'For range add and point read with a Fenwick tree, what is stored?', 'o': ['The values', 'The differences between neighbours', 'The maximums', 'Only zeros'], 'a': 1, 'hint': 'Add at l and subtract at r + 1.', 'why': 'A prefix sum of differences gives back each value, so a range add becomes two point adds.'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'i, path = 13, []\nwhile i > 0:\n    path.append(i)\n    i -= i & -i\nprint(path)', 'o': ['[13, 12, 8]', '[13, 12]', '[13, 9, 1]', '[13, 6, 3]'], 'a': 0, 'hint': '13 = 1101 in binary.', 'why': 'Drop the lowest bit each time: 1101 → 1100 → 1000 → 0, which is 13, 12, 8.'},
    {'lv': 'x', 'q': 'How many nodes does a recursive segment tree over n values need, at most?', 'o': ['n', '2n', 'About 4n', 'n²'], 'a': 2, 'hint': 'n may not be a power of two.', 'why': 'With node 1 as the root and children 2k and 2k + 1, the indexes can reach just under 4n.'},
    {'lv': 'x', 'q': 'My Calendar III works over times up to 10⁹. Why does its tree not need 4 × 10⁹ nodes?', 'o': ['Times are rounded', 'Nodes are created only where bookings actually reach', 'It uses a hash set', 'It does need them'], 'a': 1, 'hint': 'Most of the timeline is never touched.', 'why': 'A dynamic segment tree creates about log C nodes per booking, so memory grows with the bookings, not the time span.'},
    {'lv': 'x', 'q': 'For LeetCode 2407, why is the max tree indexed by value?', 'o': ['Values are sorted', 'The run can extend any run ending at a value from x − k to x − 1, which is a range of values', 'Positions are unknown', 'It is faster to type'], 'a': 1, 'hint': 'The k gap is a gap in values.', 'why': 'The question "best run ending at a value in [x − k, x − 1]" is a range maximum over values.'},
    {'lv': 'x', 'q': 'Walking down a max tree to find the first value ≥ x costs how much?', 'o': ['O(1)', 'O(log n)', 'O(n)', 'O(log² n)'], 'a': 1, 'hint': 'One node per level.', 'why': 'The walk goes from the root to one leaf, choosing left or right at each of the log n levels.'},
]

CALC = [
    {'lv': 'e', 'q': 'a = [5, 3, 8, 6, 1, 4, 7, 2]. What is the sum of a[2..5]?', 'ans': '19', 'hint': '8 + 6 + 1 + 4.', 'steps': ['<span class="eq">8 + 6 + 1 + 4 = 19</span>']},
    {'lv': 'e', 'q': 'What is lowbit(6)?', 'ans': '2', 'hint': '6 = 110 in binary.', 'steps': ['The lowest set bit of 110 is worth 2.']},
    {'lv': 'm', 'q': 'Add 3 to positions 1..4 and 2 to positions 3..6 of eight zeros. What is the total sum?', 'ans': '20', 'hint': 'Each add covers 4 positions.', 'steps': ['<span class="eq">3 × 4 + 2 × 4 = 12 + 8 = 20</span>']},
    {'lv': 'm', 'q': 'Fenwick positions 1 to 8 hold 3, 2, −1, 6, 5, 4, −3, 3. What is box 4?', 'ans': '10', 'hint': 'Box 4 covers positions 1 to 4.', 'steps': ['<span class="eq">3 + 2 + (−1) + 6 = 10</span>']},
    {'lv': 'h', 'q': 'How many inversions does [8, 4, 2, 1] have?', 'ans': '6', 'hint': 'Every pair is out of order.', 'steps': ['4 values give 4 × 3 ÷ 2 pairs.', '<span class="eq">4 × 3 ÷ 2 = 6</span>']},
    {'lv': 'h', 'q': 'Corporate Flight Bookings: [[1,2,10],[2,3,20],[2,5,25]], n = 5. How many seats are booked on flight 2?', 'ans': '55', 'hint': 'All three bookings cover flight 2.', 'steps': ['<span class="eq">10 + 20 + 25 = 55</span>']},
    {'lv': 'x', 'q': 'A Fenwick tree has n = 1,000,000. At most how many boxes does one prefix sum read?', 'ans': '20', 'hint': 'One box per set bit.', 'steps': ['A number below 2<sup>20</sup> has at most 20 set bits.', '<span class="eq">2<sup>20</sup> = 1,048,576 &gt; 10<sup>6</sup></span>']},
    {'lv': 'x', 'q': 'The bottom up tree over 8 values: how many array slots does it use, counting slot 0 that stays empty?', 'ans': '16', 'hint': '2n slots.', 'steps': ['<span class="eq">2 × 8 = 16</span>', 'Slot 0 is unused, slots 1 to 7 are inner nodes, slots 8 to 15 are leaves.']},
]

TALK = {
    'segment-tree': 'Imagine a teacher who wants the total marks of any group of students in a row, again and again, while marks keep changing. Adding every mark each time is slow. A segment tree prepares block totals in advance. The root holds the total of the whole class. Its two children hold the totals of the two halves. Their children hold quarters, and so on, until each leaf holds one student. To answer students two to five, start at the root. If a block lies completely inside the range, take its total in one go. If it lies completely outside, skip it. If it only partly overlaps, look at its two halves. In the animation, the sum of two to five uses just two ready made blocks, two to three and four to five, giving nineteen. When one mark changes, only the blocks on the path from that leaf to the root need fixing, which is about log n of them.',
    'iterative': 'The segment tree can be written without any recursion, in a single array of size two n. Put the values in the second half, at slots n to two n minus one. Then fill each slot k below n with the answer of its children, two k and two k plus one, going backwards so the children are always ready. To change a value, update its leaf and walk up by halving the slot number. To answer a range, place a left pointer on the first leaf and a right pointer just past the last leaf. If the left pointer is a right child, its parent would include something outside the range, so take it now and step right. Do the same mirrored for the right pointer. Then both pointers climb one level. When they meet, you are done. In the animation the minimum of positions one to five comes out as one, using only the green slots.',
    'lazy': 'Suppose we must add three to every value from position one to four. Changing every leaf one by one would cost the length of the range. Lazy propagation is smarter. Walk down from the root, and as soon as a block lies completely inside the range, fix that block\'s total right away, by adding three times its length, and leave a small note that says its children still owe plus three. Then stop. Do not go any deeper. Later, if a question needs to look inside that block, first push the note down to both children, fixing their totals and copying the note to them, and only then go inside. When coming back up, always recompute the parent from its children. In the animation, adding to positions one to four touches only two blocks, and the notes travel down only as far as the later question needs.',
    'fenwick': 'A Fenwick tree, also called a binary indexed tree, does prefix sums with one array and two tiny loops. The trick is in the binary form of each position. Box i covers a block that ends at i, and the block\'s length is the lowest set bit of i. So box six, which is one one zero in binary, covers positions five and six. Box eight covers positions one to eight. To read the sum of positions one to seven, start with box seven, then drop the lowest bit to reach six, then drop again to reach four, then zero, and stop. That is three boxes. To add something at position three, update box three, then add the lowest bit to reach four, then eight. Both loops take about log n steps. The lowest set bit is found with i and minus i, a neat bit trick.',
    'counting': 'Here is a different use of a Fenwick tree. Instead of positions, let it count values. Walk through a list from left to right. Before adding a value x, ask the tree how many values seen so far are at most x. Every other value already seen is bigger than x, and it came earlier, so each of those pairs is out of order. Such a pair is called an inversion, and the total count tells you how far a list is from sorted. Then add x to the tree and move on. When values are huge, like a hundred or a billion, first sort the distinct values and give each one a small rank from one up. This squeezing is called coordinate compression, and it keeps the tree small. In the animation, the list three, one, four, one, five, two has six inversions.',
    'descend': 'Sometimes we do not want a total, we want a position. Which is the first position whose value is at least x? A max segment tree answers this with a single walk. Every node knows the biggest value in its block. Start at the root. If even the root\'s maximum is smaller than x, there is no answer at all. Otherwise, look at the left child. If its maximum is at least x, the first good position must be on the left, so go left. If not, the whole left block can be skipped, so go right. Keep going until you reach a leaf. That leaf is the answer. The walk visits one node per level, so it costs log n. Ticket booking systems use exactly this to find the first row with enough free seats, and memory allocators use it to find the first free slot that is big enough.',
    'leetcode': 'The LeetCode problems in this chapter grow from simple to clever. The easy ones are corporate flight bookings, a Fenwick tree over differences for range adds, and count number of teams, which uses two Fenwick trees to count smaller and bigger ratings on each side. The medium ones are count of smaller numbers after self, a Fenwick tree over ranks walked from the right, and my calendar three, a lazy segment tree that creates nodes only where bookings land. The hard ones are create sorted array through instructions, which counts smaller and bigger values before each insert, and longest increasing subsequence two, a maximum tree indexed by value. The expert ones are booking concert tickets, which walks down a tree of free seats, and falling squares, a lazy tree with range assignment. Each one is solved in four languages, and you can replay every line.',
}

T = t.finish({
    'slug': 'segment-trees', 'title': 'Segment Trees and Fenwick Trees', 'short': 'Segment and Fenwick trees', 'emoji': '🪵', 'topic': 'segment-trees', 'prefix': 'dsaseg',
    'module': ('🌳', 'Trees and graphs'),
    'lead': 'Answer questions about any range of a list, a sum, a minimum or a maximum, and still let values change, all in log n time. Build a segment tree, write the bottom up version, add lazy notes for range updates, learn the Fenwick bit trick, count inversions and walk down a tree to find a position.',
    'desc': 'Segment trees and Fenwick trees in DSA: recursive and iterative segment trees, range queries and point updates, lazy propagation, binary indexed trees, inversion counting with coordinate compression and segment tree descent, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 30,
    'summary': 'Recursive and bottom up segment trees, lazy propagation for range updates, Fenwick trees with the lowbit trick, counting inversions with coordinate compression and walking down a max tree to find a position. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['segment tree', 'range query', 'range sum query', 'range minimum query', 'point update', 'lazy propagation', 'range update', 'fenwick tree', 'binary indexed tree', 'bit', 'lowbit', 'prefix sum', 'inversion count', 'coordinate compression', 'dynamic segment tree', 'segment tree descent', 'count of smaller numbers after self'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('balanced-trees', 'balanced-trees', '🔄 Balanced trees'),
    'next': ('tree-techniques', 'tree-techniques', '🌿 Tree techniques'),
})
