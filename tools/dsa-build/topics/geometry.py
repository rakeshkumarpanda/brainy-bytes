# Computational geometry: cross product and orientation, segment intersection, shoelace area with Pick's theorem,
# point in polygon, convex hull (monotone chain) and the closest pair of points with a sweep.
from kit4 import Topic

t = Topic()

# ---------------------------------------------------------------- lesson programs
t.code('cross', py=r'''
def cross(o, a, b):
    # z part of (a - o) × (b - o): positive = left turn, negative = right turn, 0 = straight
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


A, B = (0, 0), (4, 0)
for c in [(2, 3), (2, -1), (6, 0)]:
    v = cross(A, B, c)
    turn = "left turn" if v > 0 else "right turn" if v < 0 else "straight line"
    print(f"A -> B -> ({c[0]}, {c[1]}): cross = {v}, {turn}")
''', js=r'''
function cross(o, a, b) {
  // z part of (a - o) × (b - o): positive = left turn, negative = right turn, 0 = straight
  return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
}

const A = [0, 0], B = [4, 0];
for (const c of [[2, 3], [2, -1], [6, 0]]) {
  const v = cross(A, B, c);
  const turn = v > 0 ? "left turn" : v < 0 ? "right turn" : "straight line";
  console.log(`A -> B -> (${c[0]}, ${c[1]}): cross = ${v}, ${turn}`);
}
''', java=r'''
public class Orientation {
    static long cross(int[] o, int[] a, int[] b) {
        // z part of (a - o) × (b - o): positive = left turn, negative = right turn, 0 = straight
        return (long) (a[0] - o[0]) * (b[1] - o[1]) - (long) (a[1] - o[1]) * (b[0] - o[0]);
    }

    public static void main(String[] args) {
        int[] A = {0, 0}, B = {4, 0};
        for (int[] c : new int[][]{{2, 3}, {2, -1}, {6, 0}}) {
            long v = cross(A, B, c);
            String turn = v > 0 ? "left turn" : v < 0 ? "right turn" : "straight line";
            System.out.println("A -> B -> (" + c[0] + ", " + c[1] + "): cross = " + v + ", " + turn);
        }
    }
}
''', ts=r'''
type Pt = [number, number];

function cross(o: Pt, a: Pt, b: Pt): number {
  // z part of (a - o) × (b - o): positive = left turn, negative = right turn, 0 = straight
  return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
}

const A: Pt = [0, 0], B: Pt = [4, 0];
const tests: Pt[] = [[2, 3], [2, -1], [6, 0]];
for (const c of tests) {
  const v = cross(A, B, c);
  const turn = v > 0 ? "left turn" : v < 0 ? "right turn" : "straight line";
  console.log(`A -> B -> (${c[0]}, ${c[1]}): cross = ${v}, ${turn}`);
}
''')

t.code('segments', py=r'''
def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def on_segment(a, b, p):
    # p is already on the line through a and b: is it between them?
    return min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])


def intersect(p1, p2, p3, p4):
    d1, d2 = cross(p3, p4, p1), cross(p3, p4, p2)   # which side of segment 2 are p1 and p2
    d3, d4 = cross(p1, p2, p3), cross(p1, p2, p4)   # which side of segment 1 are p3 and p4
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True                          # they cross properly
    if d1 == 0 and on_segment(p3, p4, p1): return True
    if d2 == 0 and on_segment(p3, p4, p2): return True
    if d3 == 0 and on_segment(p1, p2, p3): return True
    if d4 == 0 and on_segment(p1, p2, p4): return True
    return False                             # touching cases handled above


tests = [((0, 0), (4, 4), (0, 4), (4, 0)),
         ((0, 0), (2, 2), (3, 3), (5, 5)),
         ((0, 0), (2, 2), (2, 2), (4, 0)),
         ((0, 0), (4, 0), (1, 1), (3, 2))]
for p1, p2, p3, p4 in tests:
    print(f"{p1}-{p2} and {p3}-{p4}:", str(intersect(p1, p2, p3, p4)).lower())
''', js=r'''
const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

function onSegment(a, b, p) {
  // p is already on the line through a and b: is it between them?
  return Math.min(a[0], b[0]) <= p[0] && p[0] <= Math.max(a[0], b[0]) &&
         Math.min(a[1], b[1]) <= p[1] && p[1] <= Math.max(a[1], b[1]);
}

function intersect(p1, p2, p3, p4) {
  const d1 = cross(p3, p4, p1), d2 = cross(p3, p4, p2);   // which side of segment 2 are p1 and p2
  const d3 = cross(p1, p2, p3), d4 = cross(p1, p2, p4);   // which side of segment 1 are p3 and p4
  if (d1 * d2 < 0 && d3 * d4 < 0) return true;             // they cross properly
  if (d1 === 0 && onSegment(p3, p4, p1)) return true;
  if (d2 === 0 && onSegment(p3, p4, p2)) return true;
  if (d3 === 0 && onSegment(p1, p2, p3)) return true;
  if (d4 === 0 && onSegment(p1, p2, p4)) return true;
  return false;                                            // touching cases handled above
}

const tests = [[[0, 0], [4, 4], [0, 4], [4, 0]],
               [[0, 0], [2, 2], [3, 3], [5, 5]],
               [[0, 0], [2, 2], [2, 2], [4, 0]],
               [[0, 0], [4, 0], [1, 1], [3, 2]]];
const f = p => `(${p[0]}, ${p[1]})`;
for (const [p1, p2, p3, p4] of tests)
  console.log(`${f(p1)}-${f(p2)} and ${f(p3)}-${f(p4)}:`, intersect(p1, p2, p3, p4));
''', java=r'''
public class SegmentIntersection {
    static long cross(int[] o, int[] a, int[] b) {
        return (long) (a[0] - o[0]) * (b[1] - o[1]) - (long) (a[1] - o[1]) * (b[0] - o[0]);
    }

    static boolean onSegment(int[] a, int[] b, int[] p) {
        // p is already on the line through a and b: is it between them?
        return Math.min(a[0], b[0]) <= p[0] && p[0] <= Math.max(a[0], b[0])
            && Math.min(a[1], b[1]) <= p[1] && p[1] <= Math.max(a[1], b[1]);
    }

    static boolean intersect(int[] p1, int[] p2, int[] p3, int[] p4) {
        long d1 = cross(p3, p4, p1), d2 = cross(p3, p4, p2);   // which side of segment 2 are p1 and p2
        long d3 = cross(p1, p2, p3), d4 = cross(p1, p2, p4);   // which side of segment 1 are p3 and p4
        if (Long.signum(d1) * Long.signum(d2) < 0 && Long.signum(d3) * Long.signum(d4) < 0) return true;
        if (d1 == 0 && onSegment(p3, p4, p1)) return true;
        if (d2 == 0 && onSegment(p3, p4, p2)) return true;
        if (d3 == 0 && onSegment(p1, p2, p3)) return true;
        if (d4 == 0 && onSegment(p1, p2, p4)) return true;
        return false;                                          // touching cases handled above
    }

    static String f(int[] p) { return "(" + p[0] + ", " + p[1] + ")"; }

    public static void main(String[] args) {
        int[][][] tests = {
            {{0, 0}, {4, 4}, {0, 4}, {4, 0}},
            {{0, 0}, {2, 2}, {3, 3}, {5, 5}},
            {{0, 0}, {2, 2}, {2, 2}, {4, 0}},
            {{0, 0}, {4, 0}, {1, 1}, {3, 2}},
        };
        for (int[][] s : tests)
            System.out.println(f(s[0]) + "-" + f(s[1]) + " and " + f(s[2]) + "-" + f(s[3]) + ": " + intersect(s[0], s[1], s[2], s[3]));
    }
}
''', ts=r'''
type Pt = [number, number];

const cross = (o: Pt, a: Pt, b: Pt): number => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

function onSegment(a: Pt, b: Pt, p: Pt): boolean {
  // p is already on the line through a and b: is it between them?
  return Math.min(a[0], b[0]) <= p[0] && p[0] <= Math.max(a[0], b[0]) &&
         Math.min(a[1], b[1]) <= p[1] && p[1] <= Math.max(a[1], b[1]);
}

function intersect(p1: Pt, p2: Pt, p3: Pt, p4: Pt): boolean {
  const d1 = cross(p3, p4, p1), d2 = cross(p3, p4, p2);   // which side of segment 2 are p1 and p2
  const d3 = cross(p1, p2, p3), d4 = cross(p1, p2, p4);   // which side of segment 1 are p3 and p4
  if (d1 * d2 < 0 && d3 * d4 < 0) return true;             // they cross properly
  if (d1 === 0 && onSegment(p3, p4, p1)) return true;
  if (d2 === 0 && onSegment(p3, p4, p2)) return true;
  if (d3 === 0 && onSegment(p1, p2, p3)) return true;
  if (d4 === 0 && onSegment(p1, p2, p4)) return true;
  return false;                                            // touching cases handled above
}

const tests: [Pt, Pt, Pt, Pt][] = [[[0, 0], [4, 4], [0, 4], [4, 0]],
                                   [[0, 0], [2, 2], [3, 3], [5, 5]],
                                   [[0, 0], [2, 2], [2, 2], [4, 0]],
                                   [[0, 0], [4, 0], [1, 1], [3, 2]]];
const f = (p: Pt): string => `(${p[0]}, ${p[1]})`;
for (const [p1, p2, p3, p4] of tests)
  console.log(`${f(p1)}-${f(p2)} and ${f(p3)}-${f(p4)}:`, intersect(p1, p2, p3, p4));
''')

t.code('shoelace', py=r'''
from math import gcd


def twice_area(poly):
    s = 0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]   # the next corner, wrapping to the first
        s += x1 * y2 - x2 * y1               # one shoelace criss-cross
    return abs(s)


def boundary_points(poly):
    b = 0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        b += gcd(abs(x2 - x1), abs(y2 - y1))  # lattice points on this edge
    return b


def half(v):
    return str(v // 2) if v % 2 == 0 else f"{v // 2}.5"


shapes = {"rectangle": [(0, 0), (4, 0), (4, 3), (0, 3)],
          "triangle": [(0, 0), (5, 0), (1, 3)],
          "L shape": [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]}
for name, poly in shapes.items():
    a2, b = twice_area(poly), boundary_points(poly)
    inside = (a2 - b + 2) // 2               # Pick: A = I + B/2 - 1
    print(f"{name}: area {half(a2)}, boundary points {b}, inside points {inside}")
''', js=r'''
const gcd = (a, b) => (b === 0 ? a : gcd(b, a % b));

function twiceArea(poly) {
  let s = 0;
  for (let i = 0; i < poly.length; i++) {
    const [x1, y1] = poly[i], [x2, y2] = poly[(i + 1) % poly.length];   // the next corner, wrapping
    s += x1 * y2 - x2 * y1;                   // one shoelace criss-cross
  }
  return Math.abs(s);
}

function boundaryPoints(poly) {
  let b = 0;
  for (let i = 0; i < poly.length; i++) {
    const [x1, y1] = poly[i], [x2, y2] = poly[(i + 1) % poly.length];
    b += gcd(Math.abs(x2 - x1), Math.abs(y2 - y1));   // lattice points on this edge
  }
  return b;
}

const half = v => (v % 2 === 0 ? String(v / 2) : `${(v - 1) / 2}.5`);

const shapes = [["rectangle", [[0, 0], [4, 0], [4, 3], [0, 3]]],
                ["triangle", [[0, 0], [5, 0], [1, 3]]],
                ["L shape", [[0, 0], [4, 0], [4, 2], [2, 2], [2, 4], [0, 4]]]];
for (const [label, poly] of shapes) {
  const a2 = twiceArea(poly), b = boundaryPoints(poly);
  const inside = (a2 - b + 2) / 2;            // Pick: A = I + B/2 - 1
  console.log(`${label}: area ${half(a2)}, boundary points ${b}, inside points ${inside}`);
}
''', java=r'''
public class Shoelace {
    static int gcd(int a, int b) { return b == 0 ? a : gcd(b, a % b); }

    static long twiceArea(int[][] poly) {
        long s = 0;
        for (int i = 0; i < poly.length; i++) {
            int[] p = poly[i], q = poly[(i + 1) % poly.length];   // the next corner, wrapping
            s += (long) p[0] * q[1] - (long) q[0] * p[1];         // one shoelace criss-cross
        }
        return Math.abs(s);
    }

    static int boundaryPoints(int[][] poly) {
        int b = 0;
        for (int i = 0; i < poly.length; i++) {
            int[] p = poly[i], q = poly[(i + 1) % poly.length];
            b += gcd(Math.abs(q[0] - p[0]), Math.abs(q[1] - p[1]));   // lattice points on this edge
        }
        return b;
    }

    static String half(long v) { return v % 2 == 0 ? String.valueOf(v / 2) : (v / 2) + ".5"; }

    public static void main(String[] args) {
        String[] names = {"rectangle", "triangle", "L shape"};
        int[][][] shapes = {
            {{0, 0}, {4, 0}, {4, 3}, {0, 3}},
            {{0, 0}, {5, 0}, {1, 3}},
            {{0, 0}, {4, 0}, {4, 2}, {2, 2}, {2, 4}, {0, 4}},
        };
        for (int k = 0; k < shapes.length; k++) {
            long a2 = twiceArea(shapes[k]);
            int b = boundaryPoints(shapes[k]);
            long inside = (a2 - b + 2) / 2;                      // Pick: A = I + B/2 - 1
            System.out.println(names[k] + ": area " + half(a2) + ", boundary points " + b + ", inside points " + inside);
        }
    }
}
''', ts=r'''
type Pt = [number, number];

const gcd = (a: number, b: number): number => (b === 0 ? a : gcd(b, a % b));

function twiceArea(poly: Pt[]): number {
  let s = 0;
  for (let i = 0; i < poly.length; i++) {
    const [x1, y1] = poly[i], [x2, y2] = poly[(i + 1) % poly.length];   // the next corner, wrapping
    s += x1 * y2 - x2 * y1;                   // one shoelace criss-cross
  }
  return Math.abs(s);
}

function boundaryPoints(poly: Pt[]): number {
  let b = 0;
  for (let i = 0; i < poly.length; i++) {
    const [x1, y1] = poly[i], [x2, y2] = poly[(i + 1) % poly.length];
    b += gcd(Math.abs(x2 - x1), Math.abs(y2 - y1));   // lattice points on this edge
  }
  return b;
}

const half = (v: number): string => (v % 2 === 0 ? String(v / 2) : `${(v - 1) / 2}.5`);

const shapes: [string, Pt[]][] = [["rectangle", [[0, 0], [4, 0], [4, 3], [0, 3]]],
                                  ["triangle", [[0, 0], [5, 0], [1, 3]]],
                                  ["L shape", [[0, 0], [4, 0], [4, 2], [2, 2], [2, 4], [0, 4]]]];
for (const [label, poly] of shapes) {
  const a2 = twiceArea(poly), b = boundaryPoints(poly);
  const inside = (a2 - b + 2) / 2;            // Pick: A = I + B/2 - 1
  console.log(`${label}: area ${half(a2)}, boundary points ${b}, inside points ${inside}`);
}
''')

t.code('pip', py=r'''
def on_edge(a, b, p):
    cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    return cross == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])


def locate(poly, p):
    inside = False
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if on_edge(a, b, p):
            return "on the edge"
        if (a[1] > p[1]) != (b[1] > p[1]):   # this edge crosses the height of p
            x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if p[0] < x:                     # the crossing is to the right of p
                inside = not inside
    return "inside" if inside else "outside"


poly = [(0, 0), (6, 0), (6, 6), (3, 3), (0, 6)]   # a square with a notch cut in the top
for p in [(1, 1), (3, 5), (6, 3), (7, 2), (3, 2)]:
    print(f"({p[0]}, {p[1]}) is {locate(poly, p)}")
''', js=r'''
function onEdge(a, b, p) {
  const cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
  return cross === 0 && Math.min(a[0], b[0]) <= p[0] && p[0] <= Math.max(a[0], b[0]) &&
         Math.min(a[1], b[1]) <= p[1] && p[1] <= Math.max(a[1], b[1]);
}

function locate(poly, p) {
  let inside = false;
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length];
    if (onEdge(a, b, p)) return "on the edge";
    if ((a[1] > p[1]) !== (b[1] > p[1])) {    // this edge crosses the height of p
      const x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]);
      if (p[0] < x) inside = !inside;         // the crossing is to the right of p
    }
  }
  return inside ? "inside" : "outside";
}

const poly = [[0, 0], [6, 0], [6, 6], [3, 3], [0, 6]];   // a square with a notch cut in the top
for (const p of [[1, 1], [3, 5], [6, 3], [7, 2], [3, 2]])
  console.log(`(${p[0]}, ${p[1]}) is ${locate(poly, p)}`);
''', java=r'''
public class PointInPolygon {
    static boolean onEdge(int[] a, int[] b, int[] p) {
        long cross = (long) (b[0] - a[0]) * (p[1] - a[1]) - (long) (b[1] - a[1]) * (p[0] - a[0]);
        return cross == 0 && Math.min(a[0], b[0]) <= p[0] && p[0] <= Math.max(a[0], b[0])
            && Math.min(a[1], b[1]) <= p[1] && p[1] <= Math.max(a[1], b[1]);
    }

    static String locate(int[][] poly, int[] p) {
        boolean inside = false;
        for (int i = 0; i < poly.length; i++) {
            int[] a = poly[i], b = poly[(i + 1) % poly.length];
            if (onEdge(a, b, p)) return "on the edge";
            if ((a[1] > p[1]) != (b[1] > p[1])) {            // this edge crosses the height of p
                double x = a[0] + (double) (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]);
                if (p[0] < x) inside = !inside;              // the crossing is to the right of p
            }
        }
        return inside ? "inside" : "outside";
    }

    public static void main(String[] args) {
        int[][] poly = {{0, 0}, {6, 0}, {6, 6}, {3, 3}, {0, 6}};   // a square with a notch cut in the top
        for (int[] p : new int[][]{{1, 1}, {3, 5}, {6, 3}, {7, 2}, {3, 2}})
            System.out.println("(" + p[0] + ", " + p[1] + ") is " + locate(poly, p));
    }
}
''', ts=r'''
type Pt = [number, number];

function onEdge(a: Pt, b: Pt, p: Pt): boolean {
  const cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
  return cross === 0 && Math.min(a[0], b[0]) <= p[0] && p[0] <= Math.max(a[0], b[0]) &&
         Math.min(a[1], b[1]) <= p[1] && p[1] <= Math.max(a[1], b[1]);
}

function locate(poly: Pt[], p: Pt): string {
  let inside = false;
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length];
    if (onEdge(a, b, p)) return "on the edge";
    if ((a[1] > p[1]) !== (b[1] > p[1])) {    // this edge crosses the height of p
      const x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]);
      if (p[0] < x) inside = !inside;         // the crossing is to the right of p
    }
  }
  return inside ? "inside" : "outside";
}

const poly: Pt[] = [[0, 0], [6, 0], [6, 6], [3, 3], [0, 6]];   // a square with a notch cut in the top
const pts: Pt[] = [[1, 1], [3, 5], [6, 3], [7, 2], [3, 2]];
for (const p of pts) console.log(`(${p[0]}, ${p[1]}) is ${locate(poly, p)}`);
''')

t.code('hull', py=r'''
def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def convex_hull(points):
    pts = sorted(set(points))                # left to right, then bottom to top
    if len(pts) <= 2:
        return pts
    lower, upper = [], []
    for p in pts:                            # lower hull, left to right
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()                      # not a left turn: the middle point is inside
        lower.append(p)
    for p in reversed(pts):                  # upper hull, right to left
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]           # the ends are shared, so drop one copy of each


pts = [(0, 0), (2, 1), (4, 0), (3, 2), (4, 4), (1, 3), (0, 4), (2, 2), (2, 5)]
hull = convex_hull(pts)
print("hull, counterclockwise:", " ".join(f"({x}, {y})" for x, y in hull))
print("fence posts used:", len(hull), "of", len(pts))
''', js=r'''
const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

function convexHull(points) {
  const pts = points.slice().sort((p, q) => p[0] - q[0] || p[1] - q[1]);   // left to right, then bottom to top
  if (pts.length <= 2) return pts;
  const lower = [], upper = [];
  for (const p of pts) {                      // lower hull, left to right
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0)
      lower.pop();                            // not a left turn: the middle point is inside
    lower.push(p);
  }
  for (const p of pts.slice().reverse()) {    // upper hull, right to left
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0)
      upper.pop();
    upper.push(p);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));   // the ends are shared
}

const pts = [[0, 0], [2, 1], [4, 0], [3, 2], [4, 4], [1, 3], [0, 4], [2, 2], [2, 5]];
const hull = convexHull(pts);
console.log("hull, counterclockwise:", hull.map(([x, y]) => `(${x}, ${y})`).join(" "));
console.log("fence posts used:", hull.length, "of", pts.length);
''', java=r'''
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class ConvexHull {
    static long cross(int[] o, int[] a, int[] b) {
        return (long) (a[0] - o[0]) * (b[1] - o[1]) - (long) (a[1] - o[1]) * (b[0] - o[0]);
    }

    static List<int[]> convexHull(int[][] points) {
        int[][] pts = points.clone();
        Arrays.sort(pts, (p, q) -> p[0] != q[0] ? p[0] - q[0] : p[1] - q[1]);   // left to right, then bottom to top
        if (pts.length <= 2) return new ArrayList<>(Arrays.asList(pts));
        List<int[]> lower = new ArrayList<>(), upper = new ArrayList<>();
        for (int[] p : pts) {                                   // lower hull, left to right
            while (lower.size() >= 2 && cross(lower.get(lower.size() - 2), lower.get(lower.size() - 1), p) <= 0)
                lower.remove(lower.size() - 1);                 // not a left turn: the middle point is inside
            lower.add(p);
        }
        for (int i = pts.length - 1; i >= 0; i--) {             // upper hull, right to left
            int[] p = pts[i];
            while (upper.size() >= 2 && cross(upper.get(upper.size() - 2), upper.get(upper.size() - 1), p) <= 0)
                upper.remove(upper.size() - 1);
            upper.add(p);
        }
        List<int[]> hull = new ArrayList<>(lower.subList(0, lower.size() - 1));   // the ends are shared
        hull.addAll(upper.subList(0, upper.size() - 1));
        return hull;
    }

    public static void main(String[] args) {
        int[][] pts = {{0, 0}, {2, 1}, {4, 0}, {3, 2}, {4, 4}, {1, 3}, {0, 4}, {2, 2}, {2, 5}};
        List<int[]> hull = convexHull(pts);
        StringBuilder sb = new StringBuilder();
        for (int[] p : hull) sb.append(sb.length() > 0 ? " " : "").append("(" + p[0] + ", " + p[1] + ")");
        System.out.println("hull, counterclockwise: " + sb);
        System.out.println("fence posts used: " + hull.size() + " of " + pts.length);
    }
}
''', ts=r'''
type Pt = [number, number];

const cross = (o: Pt, a: Pt, b: Pt): number => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

function convexHull(points: Pt[]): Pt[] {
  const pts = points.slice().sort((p, q) => p[0] - q[0] || p[1] - q[1]);   // left to right, then bottom to top
  if (pts.length <= 2) return pts;
  const lower: Pt[] = [], upper: Pt[] = [];
  for (const p of pts) {                      // lower hull, left to right
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0)
      lower.pop();                            // not a left turn: the middle point is inside
    lower.push(p);
  }
  for (const p of pts.slice().reverse()) {    // upper hull, right to left
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0)
      upper.pop();
    upper.push(p);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));   // the ends are shared
}

const pts: Pt[] = [[0, 0], [2, 1], [4, 0], [3, 2], [4, 4], [1, 3], [0, 4], [2, 2], [2, 5]];
const hull = convexHull(pts);
console.log("hull, counterclockwise:", hull.map(([x, y]) => `(${x}, ${y})`).join(" "));
console.log("fence posts used:", hull.length, "of", pts.length);
''')

t.code('closest', py=r'''
from math import sqrt


def closest_pair(points):
    pts = sorted(points)                     # sweep from left to right
    best, pair = float("inf"), None
    left = 0                                 # points before left are too far to the left
    for i in range(len(pts)):
        while (pts[i][0] - pts[left][0]) ** 2 >= best:
            left += 1                        # x gap alone is already too big
        for j in range(left, i):
            dx, dy = pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]
            d = dx * dx + dy * dy            # squared distance keeps everything whole
            if d < best:
                best, pair = d, (pts[j], pts[i])
    return best, pair


pts = [(1, 9), (4, 4), (9, 7), (5, 1), (7, 6), (2, 2), (8, 9)]
best, (a, b) = closest_pair(pts)
print(f"closest pair ({a[0]}, {a[1]}) and ({b[0]}, {b[1]})")
print(f"distance squared {best}, distance {sqrt(best):.3f}")
''', js=r'''
function closestPair(points) {
  const pts = points.slice().sort((p, q) => p[0] - q[0] || p[1] - q[1]);   // sweep from left to right
  let best = Infinity, pair = null, left = 0;   // points before left are too far to the left
  for (let i = 0; i < pts.length; i++) {
    while ((pts[i][0] - pts[left][0]) ** 2 >= best) left++;   // x gap alone is already too big
    for (let j = left; j < i; j++) {
      const dx = pts[i][0] - pts[j][0], dy = pts[i][1] - pts[j][1];
      const d = dx * dx + dy * dy;            // squared distance keeps everything whole
      if (d < best) { best = d; pair = [pts[j], pts[i]]; }
    }
  }
  return [best, pair];
}

const pts = [[1, 9], [4, 4], [9, 7], [5, 1], [7, 6], [2, 2], [8, 9]];
const [best, [a, b]] = closestPair(pts);
console.log(`closest pair (${a[0]}, ${a[1]}) and (${b[0]}, ${b[1]})`);
console.log(`distance squared ${best}, distance ${Math.sqrt(best).toFixed(3)}`);
''', java=r'''
import java.util.Arrays;

public class ClosestPair {
    public static void main(String[] args) {
        int[][] pts = {{1, 9}, {4, 4}, {9, 7}, {5, 1}, {7, 6}, {2, 2}, {8, 9}};
        Arrays.sort(pts, (p, q) -> p[0] != q[0] ? p[0] - q[0] : p[1] - q[1]);   // sweep from left to right
        long best = Long.MAX_VALUE;
        int[] a = null, b = null;
        int left = 0;                                           // points before left are too far to the left
        for (int i = 0; i < pts.length; i++) {
            while ((long) (pts[i][0] - pts[left][0]) * (pts[i][0] - pts[left][0]) >= best) left++;
            for (int j = left; j < i; j++) {
                long dx = pts[i][0] - pts[j][0], dy = pts[i][1] - pts[j][1];
                long d = dx * dx + dy * dy;                     // squared distance keeps everything whole
                if (d < best) { best = d; a = pts[j]; b = pts[i]; }
            }
        }
        System.out.println("closest pair (" + a[0] + ", " + a[1] + ") and (" + b[0] + ", " + b[1] + ")");
        System.out.println("distance squared " + best + ", distance " + String.format("%.3f", Math.sqrt(best)));
    }
}
''', ts=r'''
type Pt = [number, number];

function closestPair(points: Pt[]): [number, Pt, Pt] {
  const pts = points.slice().sort((p, q) => p[0] - q[0] || p[1] - q[1]);   // sweep from left to right
  let best = Infinity, a: Pt = pts[0], b: Pt = pts[0], left = 0;   // points before left are too far left
  for (let i = 0; i < pts.length; i++) {
    while ((pts[i][0] - pts[left][0]) ** 2 >= best) left++;   // x gap alone is already too big
    for (let j = left; j < i; j++) {
      const dx = pts[i][0] - pts[j][0], dy = pts[i][1] - pts[j][1];
      const d = dx * dx + dy * dy;            // squared distance keeps everything whole
      if (d < best) { best = d; a = pts[j]; b = pts[i]; }
    }
  }
  return [best, a, b];
}

const pts: Pt[] = [[1, 9], [4, 4], [9, 7], [5, 1], [7, 6], [2, 2], [8, 9]];
const [best, a, b] = closestPair(pts);
console.log(`closest pair (${a[0]}, ${a[1]}) and (${b[0]}, ${b[1]})`);
console.log(`distance squared ${best}, distance ${Math.sqrt(best).toFixed(3)}`);
''')

# ---------------------------------------------------------------- practice programs
t.code('p_line', py=r'''
def check_straight_line(c):
    (x0, y0), (x1, y1) = c[0], c[1]
    for x, y in c[2:]:
        # cross product of (p1 - p0) and (p - p0) is 0 exactly when p is on the line
        if (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) != 0:
            return False
    return True


print(str(check_straight_line([[1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7]])).lower())
print(str(check_straight_line([[1, 1], [2, 2], [3, 4], [4, 5], [5, 6], [7, 7]])).lower())
''', js=r'''
function checkStraightLine(c) {
  const [x0, y0] = c[0], [x1, y1] = c[1];
  for (const [x, y] of c.slice(2))
    // cross product of (p1 - p0) and (p - p0) is 0 exactly when p is on the line
    if ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) !== 0) return false;
  return true;
}

console.log(checkStraightLine([[1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7]]));
console.log(checkStraightLine([[1, 1], [2, 2], [3, 4], [4, 5], [5, 6], [7, 7]]));
''', java=r'''
public class StraightLine {
    static boolean checkStraightLine(int[][] c) {
        int x0 = c[0][0], y0 = c[0][1], x1 = c[1][0], y1 = c[1][1];
        for (int i = 2; i < c.length; i++) {
            int x = c[i][0], y = c[i][1];
            // cross product of (p1 - p0) and (p - p0) is 0 exactly when p is on the line
            if ((long) (x1 - x0) * (y - y0) - (long) (y1 - y0) * (x - x0) != 0) return false;
        }
        return true;
    }

    public static void main(String[] args) {
        System.out.println(checkStraightLine(new int[][]{{1, 2}, {2, 3}, {3, 4}, {4, 5}, {5, 6}, {6, 7}}));
        System.out.println(checkStraightLine(new int[][]{{1, 1}, {2, 2}, {3, 4}, {4, 5}, {5, 6}, {7, 7}}));
    }
}
''', ts=r'''
function checkStraightLine(c: number[][]): boolean {
  const [x0, y0] = c[0], [x1, y1] = c[1];
  for (const [x, y] of c.slice(2))
    // cross product of (p1 - p0) and (p - p0) is 0 exactly when p is on the line
    if ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) !== 0) return false;
  return true;
}

console.log(checkStraightLine([[1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7]]));
console.log(checkStraightLine([[1, 1], [2, 2], [3, 4], [4, 5], [5, 6], [7, 7]]));
''')

t.code('p_overlap', py=r'''
def is_rectangle_overlap(r1, r2):
    # they overlap when the x ranges and the y ranges both overlap with positive length
    return min(r1[2], r2[2]) > max(r1[0], r2[0]) and min(r1[3], r2[3]) > max(r1[1], r2[1])


tests = [([0, 0, 2, 2], [1, 1, 3, 3]), ([0, 0, 1, 1], [1, 0, 2, 1]), ([0, 0, 1, 1], [2, 2, 3, 3])]
for a, b in tests:
    print(str(is_rectangle_overlap(a, b)).lower())
''', js=r'''
function isRectangleOverlap(r1, r2) {
  // they overlap when the x ranges and the y ranges both overlap with positive length
  return Math.min(r1[2], r2[2]) > Math.max(r1[0], r2[0]) && Math.min(r1[3], r2[3]) > Math.max(r1[1], r2[1]);
}

const tests = [[[0, 0, 2, 2], [1, 1, 3, 3]], [[0, 0, 1, 1], [1, 0, 2, 1]], [[0, 0, 1, 1], [2, 2, 3, 3]]];
for (const [a, b] of tests) console.log(isRectangleOverlap(a, b));
''', java=r'''
public class RectangleOverlap {
    static boolean isRectangleOverlap(int[] r1, int[] r2) {
        // they overlap when the x ranges and the y ranges both overlap with positive length
        return Math.min(r1[2], r2[2]) > Math.max(r1[0], r2[0]) && Math.min(r1[3], r2[3]) > Math.max(r1[1], r2[1]);
    }

    public static void main(String[] args) {
        int[][][] tests = {{{0, 0, 2, 2}, {1, 1, 3, 3}}, {{0, 0, 1, 1}, {1, 0, 2, 1}}, {{0, 0, 1, 1}, {2, 2, 3, 3}}};
        for (int[][] t : tests) System.out.println(isRectangleOverlap(t[0], t[1]));
    }
}
''', ts=r'''
function isRectangleOverlap(r1: number[], r2: number[]): boolean {
  // they overlap when the x ranges and the y ranges both overlap with positive length
  return Math.min(r1[2], r2[2]) > Math.max(r1[0], r2[0]) && Math.min(r1[3], r2[3]) > Math.max(r1[1], r2[1]);
}

const tests: number[][][] = [[[0, 0, 2, 2], [1, 1, 3, 3]], [[0, 0, 1, 1], [1, 0, 2, 1]], [[0, 0, 1, 1], [2, 2, 3, 3]]];
for (const [a, b] of tests) console.log(isRectangleOverlap(a, b));
''')

t.code('p_square', py=r'''
def valid_square(p1, p2, p3, p4):
    pts = [p1, p2, p3, p4]
    d = sorted((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
               for i, a in enumerate(pts) for b in pts[i + 1:])   # all 6 squared distances
    # 4 equal sides, 2 equal diagonals, and each diagonal squared is twice a side squared
    return d[0] > 0 and d[0] == d[3] and d[4] == d[5] and d[4] == 2 * d[0]


print(str(valid_square([0, 0], [1, 1], [1, 0], [0, 1])).lower())
print(str(valid_square([0, 0], [1, 1], [1, 0], [0, 12])).lower())
print(str(valid_square([1, 0], [-1, 0], [0, 1], [0, -1])).lower())
''', js=r'''
function validSquare(p1, p2, p3, p4) {
  const pts = [p1, p2, p3, p4], d = [];
  for (let i = 0; i < 4; i++)
    for (let j = i + 1; j < 4; j++)
      d.push((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2);   // all 6 squared distances
  d.sort((a, b) => a - b);
  // 4 equal sides, 2 equal diagonals, and each diagonal squared is twice a side squared
  return d[0] > 0 && d[0] === d[3] && d[4] === d[5] && d[4] === 2 * d[0];
}

console.log(validSquare([0, 0], [1, 1], [1, 0], [0, 1]));
console.log(validSquare([0, 0], [1, 1], [1, 0], [0, 12]));
console.log(validSquare([1, 0], [-1, 0], [0, 1], [0, -1]));
''', java=r'''
import java.util.Arrays;

public class ValidSquare {
    static boolean validSquare(int[] p1, int[] p2, int[] p3, int[] p4) {
        int[][] pts = {p1, p2, p3, p4};
        long[] d = new long[6];
        int k = 0;
        for (int i = 0; i < 4; i++)
            for (int j = i + 1; j < 4; j++) {
                long dx = pts[i][0] - pts[j][0], dy = pts[i][1] - pts[j][1];
                d[k++] = dx * dx + dy * dy;                     // all 6 squared distances
            }
        Arrays.sort(d);
        // 4 equal sides, 2 equal diagonals, and each diagonal squared is twice a side squared
        return d[0] > 0 && d[0] == d[3] && d[4] == d[5] && d[4] == 2 * d[0];
    }

    public static void main(String[] args) {
        System.out.println(validSquare(new int[]{0, 0}, new int[]{1, 1}, new int[]{1, 0}, new int[]{0, 1}));
        System.out.println(validSquare(new int[]{0, 0}, new int[]{1, 1}, new int[]{1, 0}, new int[]{0, 12}));
        System.out.println(validSquare(new int[]{1, 0}, new int[]{-1, 0}, new int[]{0, 1}, new int[]{0, -1}));
    }
}
''', ts=r'''
function validSquare(p1: number[], p2: number[], p3: number[], p4: number[]): boolean {
  const pts = [p1, p2, p3, p4], d: number[] = [];
  for (let i = 0; i < 4; i++)
    for (let j = i + 1; j < 4; j++)
      d.push((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2);   // all 6 squared distances
  d.sort((a, b) => a - b);
  // 4 equal sides, 2 equal diagonals, and each diagonal squared is twice a side squared
  return d[0] > 0 && d[0] === d[3] && d[4] === d[5] && d[4] === 2 * d[0];
}

console.log(validSquare([0, 0], [1, 1], [1, 0], [0, 1]));
console.log(validSquare([0, 0], [1, 1], [1, 0], [0, 12]));
console.log(validSquare([1, 0], [-1, 0], [0, 1], [0, -1]));
''')

t.code('p_area', py=r'''
def compute_area(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2):
    a = (ax2 - ax1) * (ay2 - ay1)
    b = (bx2 - bx1) * (by2 - by1)
    w = max(0, min(ax2, bx2) - max(ax1, bx1))   # width of the shared part, 0 if none
    h = max(0, min(ay2, by2) - max(ay1, by1))   # height of the shared part
    return a + b - w * h                      # count the shared part only once


print(compute_area(-3, 0, 3, 4, 0, -1, 9, 2))
print(compute_area(-2, -2, 2, 2, -2, -2, 2, 2))
''', js=r'''
function computeArea(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2) {
  const a = (ax2 - ax1) * (ay2 - ay1);
  const b = (bx2 - bx1) * (by2 - by1);
  const w = Math.max(0, Math.min(ax2, bx2) - Math.max(ax1, bx1));   // width of the shared part, 0 if none
  const h = Math.max(0, Math.min(ay2, by2) - Math.max(ay1, by1));   // height of the shared part
  return a + b - w * h;                       // count the shared part only once
}

console.log(computeArea(-3, 0, 3, 4, 0, -1, 9, 2));
console.log(computeArea(-2, -2, 2, 2, -2, -2, 2, 2));
''', java=r'''
public class RectangleArea {
    static int computeArea(int ax1, int ay1, int ax2, int ay2, int bx1, int by1, int bx2, int by2) {
        int a = (ax2 - ax1) * (ay2 - ay1);
        int b = (bx2 - bx1) * (by2 - by1);
        int w = Math.max(0, Math.min(ax2, bx2) - Math.max(ax1, bx1));   // width of the shared part, 0 if none
        int h = Math.max(0, Math.min(ay2, by2) - Math.max(ay1, by1));   // height of the shared part
        return a + b - w * h;                                   // count the shared part only once
    }

    public static void main(String[] args) {
        System.out.println(computeArea(-3, 0, 3, 4, 0, -1, 9, 2));
        System.out.println(computeArea(-2, -2, 2, 2, -2, -2, 2, 2));
    }
}
''', ts=r'''
function computeArea(ax1: number, ay1: number, ax2: number, ay2: number,
                     bx1: number, by1: number, bx2: number, by2: number): number {
  const a = (ax2 - ax1) * (ay2 - ay1);
  const b = (bx2 - bx1) * (by2 - by1);
  const w = Math.max(0, Math.min(ax2, bx2) - Math.max(ax1, bx1));   // width of the shared part, 0 if none
  const h = Math.max(0, Math.min(ay2, by2) - Math.max(ay1, by1));   // height of the shared part
  return a + b - w * h;                       // count the shared part only once
}

console.log(computeArea(-3, 0, 3, 4, 0, -1, 9, 2));
console.log(computeArea(-2, -2, 2, 2, -2, -2, 2, 2));
''')

t.code('p_maxpoints', py=r'''
from math import gcd


def max_points(points):
    best = 1
    for i, (x1, y1) in enumerate(points):
        slopes = {}
        for x2, y2 in points[i + 1:]:
            dx, dy = x2 - x1, y2 - y1
            g = gcd(dx, dy)
            dx, dy = dx // g, dy // g        # reduce the direction, like a fraction
            if dx < 0 or (dx == 0 and dy < 0):
                dx, dy = -dx, -dy            # one sign for the same direction
            key = (dx, dy)
            slopes[key] = slopes.get(key, 0) + 1
            best = max(best, slopes[key] + 1)   # + 1 for point i itself
    return best


print(max_points([[1, 1], [2, 2], [3, 3]]))
print(max_points([[1, 1], [3, 2], [5, 3], [4, 1], [2, 3], [1, 4]]))
''', js=r'''
const gcd = (a, b) => (b === 0 ? Math.abs(a) : gcd(b, a % b));

function maxPoints(points) {
  let best = 1;
  for (let i = 0; i < points.length; i++) {
    const slopes = new Map();
    for (let j = i + 1; j < points.length; j++) {
      let dx = points[j][0] - points[i][0], dy = points[j][1] - points[i][1];
      const g = gcd(dx, dy);
      dx /= g; dy /= g;                       // reduce the direction, like a fraction
      if (dx < 0 || (dx === 0 && dy < 0)) { dx = -dx; dy = -dy; }   // one sign for the same direction
      const key = dx + "/" + dy;
      slopes.set(key, (slopes.get(key) || 0) + 1);
      best = Math.max(best, slopes.get(key) + 1);   // + 1 for point i itself
    }
  }
  return best;
}

console.log(maxPoints([[1, 1], [2, 2], [3, 3]]));
console.log(maxPoints([[1, 1], [3, 2], [5, 3], [4, 1], [2, 3], [1, 4]]));
''', java=r'''
import java.util.HashMap;
import java.util.Map;

public class MaxPointsOnLine {
    static int gcd(int a, int b) { return b == 0 ? Math.abs(a) : gcd(b, a % b); }

    static int maxPoints(int[][] points) {
        int best = 1;
        for (int i = 0; i < points.length; i++) {
            Map<String, Integer> slopes = new HashMap<>();
            for (int j = i + 1; j < points.length; j++) {
                int dx = points[j][0] - points[i][0], dy = points[j][1] - points[i][1];
                int g = gcd(dx, dy);
                dx /= g; dy /= g;                               // reduce the direction, like a fraction
                if (dx < 0 || (dx == 0 && dy < 0)) { dx = -dx; dy = -dy; }   // one sign for the same direction
                String key = dx + "/" + dy;
                slopes.merge(key, 1, Integer::sum);
                best = Math.max(best, slopes.get(key) + 1);     // + 1 for point i itself
            }
        }
        return best;
    }

    public static void main(String[] args) {
        System.out.println(maxPoints(new int[][]{{1, 1}, {2, 2}, {3, 3}}));
        System.out.println(maxPoints(new int[][]{{1, 1}, {3, 2}, {5, 3}, {4, 1}, {2, 3}, {1, 4}}));
    }
}
''', ts=r'''
const gcd = (a: number, b: number): number => (b === 0 ? Math.abs(a) : gcd(b, a % b));

function maxPoints(points: number[][]): number {
  let best = 1;
  for (let i = 0; i < points.length; i++) {
    const slopes = new Map<string, number>();
    for (let j = i + 1; j < points.length; j++) {
      let dx = points[j][0] - points[i][0], dy = points[j][1] - points[i][1];
      const g = gcd(dx, dy);
      dx /= g; dy /= g;                       // reduce the direction, like a fraction
      if (dx < 0 || (dx === 0 && dy < 0)) { dx = -dx; dy = -dy; }   // one sign for the same direction
      const key = dx + "/" + dy;
      const c = (slopes.get(key) || 0) + 1;
      slopes.set(key, c);
      best = Math.max(best, c + 1);           // + 1 for point i itself
    }
  }
  return best;
}

console.log(maxPoints([[1, 1], [2, 2], [3, 3]]));
console.log(maxPoints([[1, 1], [3, 2], [5, 3], [4, 1], [2, 3], [1, 4]]));
''')

t.code('p_fence', py=r'''
def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def outer_trees(trees):
    pts = sorted(map(tuple, trees))
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) < 0:
            lower.pop()                      # pop only right turns, so points on a straight edge stay
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) < 0:
            upper.pop()
        upper.append(p)
    return sorted(set(lower + upper))        # both halves share points, so remove repeats


def show(pts):
    return "[" + ", ".join(f"[{x}, {y}]" for x, y in pts) + "]"


print(show(outer_trees([[1, 1], [2, 2], [2, 0], [2, 4], [3, 3], [4, 2]])))
print(show(outer_trees([[1, 2], [2, 2], [4, 2]])))
''', js=r'''
const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
const byXY = (p, q) => p[0] - q[0] || p[1] - q[1];

function outerTrees(trees) {
  const pts = trees.slice().sort(byXY), lower = [], upper = [];
  for (const p of pts) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) < 0)
      lower.pop();                            // pop only right turns, so points on a straight edge stay
    lower.push(p);
  }
  for (const p of pts.slice().reverse()) {
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) < 0)
      upper.pop();
    upper.push(p);
  }
  const seen = new Map();                     // both halves share points, so remove repeats
  for (const p of lower.concat(upper)) seen.set(p[0] + "," + p[1], p);
  return [...seen.values()].sort(byXY);
}

const show = pts => "[" + pts.map(([x, y]) => `[${x}, ${y}]`).join(", ") + "]";
console.log(show(outerTrees([[1, 1], [2, 2], [2, 0], [2, 4], [3, 3], [4, 2]])));
console.log(show(outerTrees([[1, 2], [2, 2], [4, 2]])));
''', java=r'''
import java.util.*;

public class ErectTheFence {
    static long cross(int[] o, int[] a, int[] b) {
        return (long) (a[0] - o[0]) * (b[1] - o[1]) - (long) (a[1] - o[1]) * (b[0] - o[0]);
    }

    static List<int[]> outerTrees(int[][] trees) {
        int[][] pts = trees.clone();
        Comparator<int[]> byXY = (p, q) -> p[0] != q[0] ? p[0] - q[0] : p[1] - q[1];
        Arrays.sort(pts, byXY);
        List<int[]> lower = new ArrayList<>(), upper = new ArrayList<>();
        for (int[] p : pts) {
            while (lower.size() >= 2 && cross(lower.get(lower.size() - 2), lower.get(lower.size() - 1), p) < 0)
                lower.remove(lower.size() - 1);                 // pop only right turns, so edge points stay
            lower.add(p);
        }
        for (int i = pts.length - 1; i >= 0; i--) {
            while (upper.size() >= 2 && cross(upper.get(upper.size() - 2), upper.get(upper.size() - 1), pts[i]) < 0)
                upper.remove(upper.size() - 1);
            upper.add(pts[i]);
        }
        TreeSet<int[]> all = new TreeSet<>(byXY);               // both halves share points, so remove repeats
        all.addAll(lower);
        all.addAll(upper);
        return new ArrayList<>(all);
    }

    static String show(List<int[]> pts) {
        StringBuilder sb = new StringBuilder("[");
        for (int[] p : pts) sb.append(sb.length() > 1 ? ", " : "").append("[" + p[0] + ", " + p[1] + "]");
        return sb.append("]").toString();
    }

    public static void main(String[] args) {
        System.out.println(show(outerTrees(new int[][]{{1, 1}, {2, 2}, {2, 0}, {2, 4}, {3, 3}, {4, 2}})));
        System.out.println(show(outerTrees(new int[][]{{1, 2}, {2, 2}, {4, 2}})));
    }
}
''', ts=r'''
type Pt = [number, number];

const cross = (o: Pt, a: Pt, b: Pt): number => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
const byXY = (p: Pt, q: Pt): number => p[0] - q[0] || p[1] - q[1];

function outerTrees(trees: Pt[]): Pt[] {
  const pts = trees.slice().sort(byXY), lower: Pt[] = [], upper: Pt[] = [];
  for (const p of pts) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) < 0)
      lower.pop();                            // pop only right turns, so points on a straight edge stay
    lower.push(p);
  }
  for (const p of pts.slice().reverse()) {
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) < 0)
      upper.pop();
    upper.push(p);
  }
  const seen = new Map<string, Pt>();         // both halves share points, so remove repeats
  for (const p of lower.concat(upper)) seen.set(p[0] + "," + p[1], p);
  return [...seen.values()].sort(byXY);
}

const show = (pts: Pt[]): string => "[" + pts.map(([x, y]) => `[${x}, ${y}]`).join(", ") + "]";
console.log(show(outerTrees([[1, 1], [2, 2], [2, 0], [2, 4], [3, 3], [4, 2]])));
console.log(show(outerTrees([[1, 2], [2, 2], [4, 2]])));
''')

t.code('p_rectarea2', py=r'''
MOD = 10**9 + 7


def rectangle_area(rects):
    xs = sorted({x for r in rects for x in (r[0], r[2])})   # every left or right edge
    total = 0
    for x1, x2 in zip(xs, xs[1:]):           # one vertical strip at a time
        spans = sorted((r[1], r[3]) for r in rects if r[0] <= x1 and r[2] >= x2)
        covered, top = 0, None
        for y1, y2 in spans:                 # merge the y ranges that cover this strip
            if top is None or y1 > top:
                covered += y2 - y1
                top = y2
            elif y2 > top:
                covered += y2 - top
                top = y2
        total = (total + (x2 - x1) * covered) % MOD
    return total


print(rectangle_area([[0, 0, 2, 2], [1, 0, 2, 3], [1, 0, 3, 1]]))
print(rectangle_area([[0, 0, 1000000000, 1000000000]]))
''', js=r'''
const MOD = 1000000007;

function mulMod(a, b) {
  // a × b can pass 2^53, so multiply in two halves of b to stay exact
  const hi = Math.floor(b / 32768), lo = b % 32768;
  return ((a * hi) % MOD * 32768 + a * lo) % MOD;
}

function rectangleArea(rects) {
  const xs = [...new Set(rects.flatMap(r => [r[0], r[2]]))].sort((a, b) => a - b);   // every left or right edge
  let total = 0;
  for (let k = 0; k + 1 < xs.length; k++) {   // one vertical strip at a time
    const x1 = xs[k], x2 = xs[k + 1];
    const spans = rects.filter(r => r[0] <= x1 && r[2] >= x2).map(r => [r[1], r[3]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    let covered = 0, top = null;
    for (const [y1, y2] of spans) {           // merge the y ranges that cover this strip
      if (top === null || y1 > top) { covered += y2 - y1; top = y2; }
      else if (y2 > top) { covered += y2 - top; top = y2; }
    }
    total = (total + mulMod((x2 - x1) % MOD, covered % MOD)) % MOD;
  }
  return total;
}

console.log(rectangleArea([[0, 0, 2, 2], [1, 0, 2, 3], [1, 0, 3, 1]]));
console.log(rectangleArea([[0, 0, 1000000000, 1000000000]]));
''', java=r'''
import java.util.*;

public class RectangleAreaII {
    static final long MOD = 1_000_000_007L;

    static int rectangleArea(int[][] rects) {
        TreeSet<Integer> set = new TreeSet<>();
        for (int[] r : rects) { set.add(r[0]); set.add(r[2]); }   // every left or right edge
        Integer[] xs = set.toArray(new Integer[0]);
        long total = 0;
        for (int k = 0; k + 1 < xs.length; k++) {              // one vertical strip at a time
            int x1 = xs[k], x2 = xs[k + 1];
            List<int[]> spans = new ArrayList<>();
            for (int[] r : rects) if (r[0] <= x1 && r[2] >= x2) spans.add(new int[]{r[1], r[3]});
            spans.sort((a, b) -> a[0] != b[0] ? Integer.compare(a[0], b[0]) : Integer.compare(a[1], b[1]));
            long covered = 0;
            Long top = null;
            for (int[] s : spans) {                             // merge the y ranges that cover this strip
                if (top == null || s[0] > top) { covered += s[1] - s[0]; top = (long) s[1]; }
                else if (s[1] > top) { covered += s[1] - top; top = (long) s[1]; }
            }
            total = (total + (long) (x2 - x1) % MOD * (covered % MOD)) % MOD;
        }
        return (int) total;
    }

    public static void main(String[] args) {
        System.out.println(rectangleArea(new int[][]{{0, 0, 2, 2}, {1, 0, 2, 3}, {1, 0, 3, 1}}));
        System.out.println(rectangleArea(new int[][]{{0, 0, 1000000000, 1000000000}}));
    }
}
''', ts=r'''
const MOD = 1000000007;

function mulMod(a: number, b: number): number {
  // a × b can pass 2^53, so multiply in two halves of b to stay exact
  const hi = Math.floor(b / 32768), lo = b % 32768;
  return ((a * hi) % MOD * 32768 + a * lo) % MOD;
}

function rectangleArea(rects: number[][]): number {
  const xs = [...new Set(rects.flatMap(r => [r[0], r[2]]))].sort((a, b) => a - b);   // every left or right edge
  let total = 0;
  for (let k = 0; k + 1 < xs.length; k++) {   // one vertical strip at a time
    const x1 = xs[k], x2 = xs[k + 1];
    const spans = rects.filter(r => r[0] <= x1 && r[2] >= x2).map(r => [r[1], r[3]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    let covered = 0, top: number | null = null;
    for (const [y1, y2] of spans) {           // merge the y ranges that cover this strip
      if (top === null || y1 > top) { covered += y2 - y1; top = y2; }
      else if (y2 > top) { covered += y2 - top; top = y2; }
    }
    total = (total + mulMod((x2 - x1) % MOD, covered % MOD)) % MOD;
  }
  return total;
}

console.log(rectangleArea([[0, 0, 2, 2], [1, 0, 2, 3], [1, 0, 3, 1]]));
console.log(rectangleArea([[0, 0, 1000000000, 1000000000]]));
''')

t.code('p_darts', py=r'''
from math import sqrt


def num_points(darts, r):
    def count(cx, cy):
        return sum((x - cx) ** 2 + (y - cy) ** 2 <= r * r + 1e-7 for x, y in darts)

    best = 1                                 # one dart always fits
    n = len(darts)
    for i in range(n):
        for j in range(i + 1, n):
            (x1, y1), (x2, y2) = darts[i], darts[j]
            d2 = (x2 - x1) ** 2 + (y2 - y1) ** 2
            if d2 > 4 * r * r:
                continue                     # too far apart to share a circle
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            h = sqrt(r * r - d2 / 4)         # from the midpoint to each centre
            d = sqrt(d2)
            ux, uy = -(y2 - y1) / d, (x2 - x1) / d   # unit step at right angles to the pair
            for s in (1, -1):                # two circles pass through both darts
                best = max(best, count(mx + s * h * ux, my + s * h * uy))
    return best


print(num_points([[-2, 0], [2, 0], [0, 2], [0, -2]], 2))
print(num_points([[-3, 0], [3, 0], [2, 6], [5, 4], [0, 9], [7, 8]], 5))
''', js=r'''
function numPoints(darts, r) {
  const count = (cx, cy) => darts.filter(([x, y]) => (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 1e-7).length;
  let best = 1;                               // one dart always fits
  for (let i = 0; i < darts.length; i++)
    for (let j = i + 1; j < darts.length; j++) {
      const [x1, y1] = darts[i], [x2, y2] = darts[j];
      const d2 = (x2 - x1) ** 2 + (y2 - y1) ** 2;
      if (d2 > 4 * r * r) continue;           // too far apart to share a circle
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      const h = Math.sqrt(r * r - d2 / 4);    // from the midpoint to each centre
      const d = Math.sqrt(d2);
      const ux = -(y2 - y1) / d, uy = (x2 - x1) / d;   // unit step at right angles to the pair
      for (const s of [1, -1])                // two circles pass through both darts
        best = Math.max(best, count(mx + s * h * ux, my + s * h * uy));
    }
  return best;
}

console.log(numPoints([[-2, 0], [2, 0], [0, 2], [0, -2]], 2));
console.log(numPoints([[-3, 0], [3, 0], [2, 6], [5, 4], [0, 9], [7, 8]], 5));
''', java=r'''
public class Dartboard {
    static int count(int[][] darts, double cx, double cy, int r) {
        int c = 0;
        for (int[] p : darts)
            if ((p[0] - cx) * (p[0] - cx) + (p[1] - cy) * (p[1] - cy) <= r * r + 1e-7) c++;
        return c;
    }

    static int numPoints(int[][] darts, int r) {
        int best = 1;                                           // one dart always fits
        for (int i = 0; i < darts.length; i++)
            for (int j = i + 1; j < darts.length; j++) {
                int x1 = darts[i][0], y1 = darts[i][1], x2 = darts[j][0], y2 = darts[j][1];
                double d2 = (double) (x2 - x1) * (x2 - x1) + (double) (y2 - y1) * (y2 - y1);
                if (d2 > 4.0 * r * r) continue;                 // too far apart to share a circle
                double mx = (x1 + x2) / 2.0, my = (y1 + y2) / 2.0;
                double h = Math.sqrt(r * r - d2 / 4);           // from the midpoint to each centre
                double d = Math.sqrt(d2);
                double ux = -(y2 - y1) / d, uy = (x2 - x1) / d; // unit step at right angles to the pair
                for (int s : new int[]{1, -1})                  // two circles pass through both darts
                    best = Math.max(best, count(darts, mx + s * h * ux, my + s * h * uy, r));
            }
        return best;
    }

    public static void main(String[] args) {
        System.out.println(numPoints(new int[][]{{-2, 0}, {2, 0}, {0, 2}, {0, -2}}, 2));
        System.out.println(numPoints(new int[][]{{-3, 0}, {3, 0}, {2, 6}, {5, 4}, {0, 9}, {7, 8}}, 5));
    }
}
''', ts=r'''
function numPoints(darts: number[][], r: number): number {
  const count = (cx: number, cy: number): number =>
    darts.filter(([x, y]) => (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 1e-7).length;
  let best = 1;                               // one dart always fits
  for (let i = 0; i < darts.length; i++)
    for (let j = i + 1; j < darts.length; j++) {
      const [x1, y1] = darts[i], [x2, y2] = darts[j];
      const d2 = (x2 - x1) ** 2 + (y2 - y1) ** 2;
      if (d2 > 4 * r * r) continue;           // too far apart to share a circle
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      const h = Math.sqrt(r * r - d2 / 4);    // from the midpoint to each centre
      const d = Math.sqrt(d2);
      const ux = -(y2 - y1) / d, uy = (x2 - x1) / d;   // unit step at right angles to the pair
      for (const s of [1, -1])                // two circles pass through both darts
        best = Math.max(best, count(mx + s * h * ux, my + s * h * uy));
    }
  return best;
}

console.log(numPoints([[-2, 0], [2, 0], [0, 2], [0, -2]], 2));
console.log(numPoints([[-3, 0], [3, 0], [2, 6], [5, 4], [0, 9], [7, 8]], 5));
''')
t.leet(1232, 'e', 'p_line', title='Check If It Is a Straight Line', url='https://leetcode.com/problems/check-if-it-is-a-straight-line/', diff='Easy',
       statement='<p>Given a list of points, return true if they all lie on one straight line.</p>',
       example='[[1,2],[2,3],[3,4],[4,5],[5,6],[6,7]]  →  true\n[[1,1],[2,2],[3,4],[4,5],[5,6],[7,7]]  →  false',
       hint='Use the cross product with the first two points, not the slope, so you never divide by zero.',
       approach='<p>Take the direction from point 0 to point 1. Every other point p must give a cross product of 0 with that direction, measured from point 0. Whole numbers only, so there are no rounding problems.</p>',
       time='O(n)', space='O(1)')
t.leet(836, 'e', 'p_overlap', title='Rectangle Overlap', url='https://leetcode.com/problems/rectangle-overlap/', diff='Easy',
       statement='<p>Two axis aligned rectangles are given as [x1, y1, x2, y2]. Return true if they overlap with a positive area. Touching at an edge or a corner does not count.</p>',
       example='[0,0,2,2], [1,1,3,3]  →  true\n[0,0,1,1], [1,0,2,1]  →  false\n[0,0,1,1], [2,2,3,3]  →  false',
       hint='Check the x ranges and the y ranges on their own.',
       approach='<p>Two ranges overlap when the smaller right end is bigger than the larger left end. The rectangles overlap when that is true for x and for y together.</p>',
       time='O(1)', space='O(1)')
t.leet(593, 'm', 'p_square', title='Valid Square', url='https://leetcode.com/problems/valid-square/', diff='Medium',
       statement='<p>Given four points in any order, return true if they are the corners of a square with a positive side.</p>',
       example='[0,0], [1,1], [1,0], [0,1]  →  true\n[0,0], [1,1], [1,0], [0,12]  →  false\n[1,0], [-1,0], [0,1], [0,-1]  →  true',
       hint='Look at all six distances between the four points.',
       approach='<p>Compute the six squared distances and sort them. A square has four equal sides and two equal diagonals, and each diagonal squared is twice a side squared, by Pythagoras. The smallest one must also be positive, so the points are not all the same.</p>',
       time='O(1)', space='O(1)')
t.leet(223, 'm', 'p_area', title='Rectangle Area', url='https://leetcode.com/problems/rectangle-area/', diff='Medium',
       statement='<p>Two axis aligned rectangles are given by their bottom left and top right corners. Return the total area they cover together.</p>',
       example='(-3,0,3,4) and (0,-1,9,2)  →  45\n(-2,-2,2,2) and (-2,-2,2,2)  →  16',
       hint='Add both areas and take away the shared part once.',
       approach='<p>The shared part has width max(0, min(right ends) − max(left ends)) and a height worked out the same way. The answer is area A + area B − shared width × shared height.</p>',
       time='O(1)', space='O(1)')
t.leet(149, 'h', 'p_maxpoints', title='Max Points on a Line', url='https://leetcode.com/problems/max-points-on-a-line/', diff='Hard',
       statement='<p>Given a list of distinct points, return the largest number of them that lie on one straight line.</p>',
       example='[[1,1],[2,2],[3,3]]  →  3\n[[1,1],[3,2],[5,3],[4,1],[2,3],[1,4]]  →  4',
       hint='Fix one point and group the others by direction.',
       approach='<p>For each point i, find the direction to every later point as (dx, dy) divided by their gcd, with one sign rule so opposite directions match. Points with the same direction from i lie on one line through i. Count them in a hash map. Whole number pairs avoid the rounding trouble of decimal slopes.</p>',
       time='O(n² log C)', space='O(n)')
t.leet(587, 'h', 'p_fence', title='Erect the Fence', url='https://leetcode.com/problems/erect-the-fence/', diff='Hard',
       statement='<p>Trees stand at given points in a garden. Return every tree that lies on the fence, which is the shortest loop around all of them. Trees on a straight part of the fence count too.</p>',
       example='[[1,1],[2,2],[2,0],[2,4],[3,3],[4,2]]  →  [[1,1],[2,0],[4,2],[3,3],[2,4]]\n[[1,2],[2,2],[4,2]]  →  [[4,2],[2,2],[1,2]]',
       hint='Use the monotone chain hull, but keep points where the cross product is 0.',
       approach='<p>Sort the points and build the lower and upper chains as in the lesson. Pop a point only for a real right turn (cross &lt; 0), so trees on a straight edge stay. When all trees are in one line, both chains hold every tree, so remove repeats at the end.</p>',
       time='O(n log n)', space='O(n)')
t.leet(850, 'x', 'p_rectarea2', title='Rectangle Area II', url='https://leetcode.com/problems/rectangle-area-ii/', diff='Hard',
       statement='<p>Given several axis aligned rectangles, return the total area they cover, counting overlaps only once, modulo 1,000,000,007.</p>',
       example='[[0,0,2,2],[1,0,2,3],[1,0,3,1]]  →  6\n[[0,0,1000000000,1000000000]]  →  49',
       hint='Cut the plane into vertical strips at every rectangle edge.',
       approach='<p>This is a sweep line. Between two neighbouring x edges, the same rectangles cover the whole strip. Collect their y ranges, sort them and merge overlaps to get the covered height. Add width × height for every strip. With n rectangles this simple version takes O(n² log n). A segment tree over y makes it O(n log n).</p>',
       time='O(n² log n)', space='O(n)')
t.leet(1453, 'x', 'p_darts', title='Maximum Number of Darts Inside of a Circular Dartboard', url='https://leetcode.com/problems/maximum-number-of-darts-inside-of-a-circular-dartboard/', diff='Hard',
       statement='<p>Darts land at given points. Place a dartboard of radius r anywhere. Return the largest number of darts that can lie inside or on the board.</p>',
       example='darts = [[-2,0],[2,0],[0,2],[0,-2]], r = 2  →  4\ndarts = [[-3,0],[3,0],[2,6],[5,4],[0,9],[7,8]], r = 5  →  5',
       hint='A best circle can always be slid until two darts sit on its edge.',
       approach='<p>For each pair of darts no more than 2r apart, two circles of radius r pass through both. Their centres lie on the line at right angles through the midpoint, at distance √(r² − d²/4). Count the darts inside each circle, with a tiny tolerance for rounding.</p>',
       time='O(n³)', space='O(1)')

# ---------------------------------------------------------------- page
PARTS = [
    dict(id='cross-product', emoji='↪️', title='Cross product: left turn or right turn', html='''
<p>You walk from A to B and then look at point C. Is C on your left, on your right, or straight ahead? Computational geometry answers almost every question with this one test. The <b>cross product</b> of the arrows A→B and A→C is a single number. Positive means a left turn (counterclockwise), negative means a right turn (clockwise), and 0 means the three points are on one line. It uses only multiplication and subtraction, so with whole number points the answer is always exact.</p>
<div class="viz" data-viz="pk" data-pk="geocross"></div>
<div class="c3" data-k="cross" data-label="Orientation of three points with the cross product"></div>
<span class="eq">cross(A, B, C) = (B<sub>x</sub> − A<sub>x</sub>)(C<sub>y</sub> − A<sub>y</sub>) − (B<sub>y</sub> − A<sub>y</sub>)(C<sub>x</sub> − A<sub>x</sub>)</span>
<div class="tip">The size of the cross product is twice the area of triangle ABC. Its sign tells the direction of the turn. Avoid slopes and angles when you can, because they need division and decimals.</div>
'''),
    dict(id='segment-intersection', emoji='✖️', title='Do two segments cross?', html='''
<p>Two roads are drawn as straight segments on a map. Do they meet? Segment 1 and segment 2 cross when the ends of segment 1 are on <b>opposite sides</b> of segment 2, and the ends of segment 2 are on opposite sides of segment 1. Each side test is one cross product. If a cross product is 0, an end point lies on the other line, so we also check that it lies between the ends. That catches segments that only touch.</p>
<div class="viz" data-viz="pk" data-pk="geoseg"></div>
<div class="c3" data-k="segments" data-label="Segment intersection with four cross products"></div>
<span class="eq">cross when d₁ × d₂ &lt; 0 and d₃ × d₄ &lt; 0, or a zero d with its point on the other segment</span>
'''),
    dict(id='polygon-area', emoji='👟', title='Shoelace formula and Pick\'s theorem', html='''
<p>A farmer knows the corners of a field and wants its area. Walk around the corners in order. For each edge from (x₁, y₁) to (x₂, y₂), add x₁y₂ − x₂y₁. Half of the total, without its sign, is the area. Writing the numbers in two columns and multiplying across looks like lacing a shoe, which gives the <b>shoelace formula</b> its name. If the corners are whole numbers, <b>Pick\'s theorem</b> even counts the grid points: the area A, the boundary points B and the inside points I satisfy A = I + B/2 − 1.</p>
<div class="viz" data-viz="pk" data-pk="geoshoe"></div>
<div class="c3" data-k="shoelace" data-label="Shoelace area, boundary points with gcd, and Pick\'s theorem"></div>
<span class="eq">Area = ½ | Σ (x<sub>i</sub> y<sub>i+1</sub> − x<sub>i+1</sub> y<sub>i</sub>) | &nbsp;&nbsp;&nbsp; edge grid points = gcd(|Δx|, |Δy|) &nbsp;&nbsp;&nbsp; I = A − B/2 + 1</span>
<div class="exam">The total is positive when the corners go counterclockwise and negative when they go clockwise. Some programs use that sign to tell the outside edge of a shape from a hole.</div>
'''),
    dict(id='point-in-polygon', emoji='📍', title='Point in polygon: count the crossings', html='''
<p>A delivery app must decide if your home is inside its service area. Draw a ray from the point straight to the right. Every time it crosses the boundary, you switch between inside and outside. So an <b>odd</b> number of crossings means inside and an <b>even</b> number means outside. This is the <b>ray casting</b> test. Count an edge only when it goes from below the point to above it (or back), so a corner exactly at the point\'s height is not counted twice. Points on the boundary itself are checked first with the cross product.</p>
<div class="viz" data-viz="pk" data-pk="geopip"></div>
<div class="c3" data-k="pip" data-label="Ray casting on a polygon with a notch"></div>
<div class="tip">This works for any simple polygon, even one with dents. For a convex polygon there is a faster O(log n) test with binary search over the cross products.</div>
'''),
    dict(id='convex-hull', emoji='🪢', title='Convex hull: a rubber band around the points', html='''
<p>Stretch a rubber band around nails on a board and let go. The shape it snaps to is the <b>convex hull</b>. Andrew\'s <b>monotone chain</b> builds it in O(n log n). Sort the points from left to right. Walk through them and build the lower half, keeping a stack. Before adding a point, pop the top while the last two points and the new one do not make a left turn, because the popped point would sit inside the band. Then do the same from right to left for the upper half and join the two halves.</p>
<div class="viz" data-viz="pk" data-pk="geohull"></div>
<div class="c3" data-k="hull" data-label="Monotone chain convex hull"></div>
<span class="eq">pop while cross(second last, last, new point) ≤ 0</span>
<div class="exam">Graham scan (1972) and Andrew\'s monotone chain (1979) both take O(n log n), which is the best possible when the points are given in any order, because sorting can be reduced to finding a hull.</div>
'''),
    dict(id='closest-pair', emoji='🤏', title='Closest pair of points with a sweep line', html='''
<p>An air traffic screen wants the two planes closest together. Checking every pair takes O(n²). A <b>sweep line</b> moves from left to right over points sorted by x and keeps the best distance d found so far. Points more than d to the left of the current point can never beat d, so they leave the window for good. We compare the new point only with the points still in the window. Squared distances keep everything in whole numbers until the very end.</p>
<div class="viz" data-viz="pk" data-pk="geoclose"></div>
<div class="c3" data-k="closest" data-label="Closest pair with a left to right sweep"></div>
<div class="tip">This simple version is fast for spread out points. For a guaranteed O(n log n), keep the window sorted by y in a balanced tree and check only points within d above and below, or use the divide and conquer method by Shamos and Hoey.</div>
'''),
    dict(id='leetcode', emoji='🏆', title='LeetCode problems in this chapter', html='''
<p>Each problem is solved in the Practice section in Python, JavaScript, Java and TypeScript, with line by line replay.</p>
<div class="tw"><table class="jt lc-table"><tr><th>LeetCode</th><th>Level here</th><th>Idea</th></tr>
<tr><td><a href="#lc1232">1232. Check If It Is a Straight Line</a></td><td>Easy</td><td>cross product is 0</td></tr>
<tr><td><a href="#lc836">836. Rectangle Overlap</a></td><td>Easy</td><td>overlap in x and in y</td></tr>
<tr><td><a href="#lc593">593. Valid Square</a></td><td>Medium</td><td>six squared distances</td></tr>
<tr><td><a href="#lc223">223. Rectangle Area</a></td><td>Medium</td><td>add both, take away the overlap</td></tr>
<tr><td><a href="#lc149">149. Max Points on a Line</a></td><td>Hard</td><td>reduced directions in a hash map</td></tr>
<tr><td><a href="#lc587">587. Erect the Fence</a></td><td>Hard</td><td>hull that keeps edge points</td></tr>
<tr><td><a href="#lc850">850. Rectangle Area II</a></td><td>Expert</td><td>sweep line over x strips</td></tr>
<tr><td><a href="#lc1453">1453. Darts Inside a Circular Dartboard</a></td><td>Expert</td><td>circles through two darts</td></tr></table></div>
'''),
]

VIZ_JS = r'''
(() => {
  const D = PK.defs;
  const rnd = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));
  const S = 34, P = 24, N = 9;
  const X = x => P + x * S, Y = y => P + (N - y) * S;
  const SIZE = 2 * P + N * S;
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const pairs = s => { const v = PK.parseList(s); if (!v || v.length % 2) return null; const out = []; for (let i = 0; i < v.length; i += 2) out.push([v[i], v[i + 1]]); return out; };
  const okPts = (pts, lo, hi) => pts && pts.length >= lo && pts.length <= hi && pts.every(p => p.every(c => Number.isInteger(c) && c >= 0 && c <= N));
  const distinct = pts => new Set(pts.map(p => p.join(','))).size === pts.length;
  const fmt = p => `(${p[0]}, ${p[1]})`;
  const plane = (label, nodes, edges, ncls = {}, ecls = {}, extraW = 0) => ({ t: 'graph', label, w: SIZE + extraW, h: SIZE, r: 11, nodes: nodes.map(([id, x, y, txt]) => [id, X(x), Y(y), txt]), edges, ncls, ecls });
  const randPts = (n) => { const s = new Set(); while (s.size < n) s.add(rnd(0, N) + ',' + rnd(0, N)); return [...s].map(k => k.split(',').map(Number)); };
  const flat = pts => pts.map(p => p.join(', ')).join(',  ');

  /* ---------- orientation ---------- */
  D.geocross = el => PK.widget(el, {
    title: 'Which way do I turn?', sub: 'Walk from A to B, then look at C. The sign of the cross product tells left, right or straight. Coordinates from 0 to 9.',
    inputs: [{ k: 'a', label: 'A', type: 'list', val: '1, 1', w: 70 }, { k: 'b', label: 'B', type: 'list', val: '7, 2', w: 70 }, { k: 'c', label: 'C', type: 'list', val: '4, 6', w: 70 }],
    random: () => { const [a, b, c] = randPts(3); return { a: a.join(', '), b: b.join(', '), c: c.join(', ') }; },
    check: v => { const p = [v.a, v.b, v.c].map(pairs); return p.every(q => okPts(q, 1, 1)) && distinct(p.map(q => q[0])) ? '' : 'Give three different points, each as x, y with whole numbers from 0 to 9.'; },
    frames: ({ a, b, c }) => {
      const A = pairs(a)[0], B = pairs(b)[0], C = pairs(c)[0], F = [];
      const nodes = [['A', A[0], A[1]], ['B', B[0], B[1]], ['C', C[0], C[1]]];
      const pic = (edges, ncls = {}, ecls = {}) => [plane('Points on a 10 by 10 grid', nodes, edges, ncls, ecls)];
      F.push({ mood: 'think', msg: `A ${fmt(A)}, B ${fmt(B)}, C ${fmt(C)}. First the arrow from A to B.`, vars: {}, layers: pic([['A', 'B']], { A: 'look', B: 'look' }, { 'A-B': 'cur' }) });
      const ux = B[0] - A[0], uy = B[1] - A[1], vx = C[0] - A[0], vy = C[1] - A[1];
      F.push({ mood: 'work', msg: `A→B is (${ux}, ${uy}). A→C is (${vx}, ${vy}).`, vars: { 'A→B': `(${ux}, ${uy})`, 'A→C': `(${vx}, ${vy})` }, layers: pic([['A', 'B'], ['A', 'C']], { C: 'look' }, { 'A-B': 'cur', 'A-C': 'look' }) });
      const v = ux * vy - uy * vx;
      F.push({ mood: 'work', msg: `cross = ${ux} × ${vy} − ${uy} × ${vx} = <b>${v}</b>.`, vars: { cross: v }, layers: pic([['A', 'B'], ['A', 'C']], { C: 'look' }, { 'A-B': 'cur', 'A-C': 'look' }) });
      const turn = v > 0 ? 'left' : v < 0 ? 'right' : 'straight';
      F.push({ mood: v ? 'happy' : 'wow', fx: 'rain', msg: v > 0 ? `Positive, so C is on the <b>left</b>: A, B, C turn counterclockwise. Triangle ABC has area ${Math.abs(v) / 2}.` : v < 0 ? `Negative, so C is on the <b>right</b>: A, B, C turn clockwise. Triangle ABC has area ${Math.abs(v) / 2}.` : 'Zero, so A, B and C lie on <b>one straight line</b>.', vars: { cross: v, turn }, layers: pic([['A', 'B'], ['B', 'C'], ['A', 'C']], { C: v > 0 ? 'yes' : v < 0 ? 'no' : 'sel' }, { 'A-B': 'cur', 'B-C': v > 0 ? 'yes' : v < 0 ? 'no' : 'look' }) });
      return F;
    }
  });

  /* ---------- segment intersection ---------- */
  D.geoseg = el => PK.widget(el, {
    title: 'Opposite sides, both ways', sub: 'Segment 1 is P1 P2 and segment 2 is P3 P4. Each d is the cross product that says which side a point is on.',
    inputs: [{ k: 's1', label: 'P1, P2', type: 'list', val: '1, 1, 8, 6', w: 110 }, { k: 's2', label: 'P3, P4', type: 'list', val: '2, 7, 7, 2', w: 110 }],
    random: () => { const p = randPts(4); return { s1: flat(p.slice(0, 2)), s2: flat(p.slice(2)) }; },
    check: v => { const a = pairs(v.s1), b = pairs(v.s2); return okPts(a, 2, 2) && okPts(b, 2, 2) && distinct(a.concat(b)) ? '' : 'Give four different points: x1, y1, x2, y2 for each segment, whole numbers from 0 to 9.'; },
    frames: ({ s1, s2 }) => {
      const [p1, p2] = pairs(s1), [p3, p4] = pairs(s2), F = [];
      const nodes = [['1', p1[0], p1[1], 'P1'], ['2', p2[0], p2[1], 'P2'], ['3', p3[0], p3[1], 'P3'], ['4', p4[0], p4[1], 'P4']];
      const ed = [['1', '2'], ['3', '4']];
      const pic = (ncls = {}, ecls = {}) => [plane('Two segments', nodes, ed, ncls, ecls)];
      const side = d => (d > 0 ? 'left' : d < 0 ? 'right' : 'on the line');
      const d1 = cross(p3, p4, p1), d2 = cross(p3, p4, p2), d3 = cross(p1, p2, p3), d4 = cross(p1, p2, p4);
      F.push({ mood: 'think', msg: `Segment 1 from ${fmt(p1)} to ${fmt(p2)}, segment 2 from ${fmt(p3)} to ${fmt(p4)}.`, vars: {}, layers: pic() });
      F.push({ mood: 'work', msg: `Seen from segment 2: P1 is ${side(d1)} (d1 = ${d1}) and P2 is ${side(d2)} (d2 = ${d2}).`, vars: { d1, d2 }, layers: pic({ 1: 'look', 2: 'look' }, { '3-4': 'cur' }) });
      F.push({ mood: 'work', msg: `Seen from segment 1: P3 is ${side(d3)} (d3 = ${d3}) and P4 is ${side(d4)} (d4 = ${d4}).`, vars: { d1, d2, d3, d4 }, layers: pic({ 3: 'look', 4: 'look' }, { '1-2': 'cur' }) });
      const on = (a, b, p) => Math.min(a[0], b[0]) <= p[0] && p[0] <= Math.max(a[0], b[0]) && Math.min(a[1], b[1]) <= p[1] && p[1] <= Math.max(a[1], b[1]);
      let ans = false, why = '';
      if (d1 * d2 < 0 && d3 * d4 < 0) { ans = true; why = 'Both pairs are on opposite sides, so the segments <b>cross</b>.'; }
      else {
        const touch = [[d1, p3, p4, p1, 'P1'], [d2, p3, p4, p2, 'P2'], [d3, p1, p2, p3, 'P3'], [d4, p1, p2, p4, 'P4']].find(([d, a, b, p]) => d === 0 && on(a, b, p));
        if (touch) { ans = true; why = `${touch[4]} lies on the other segment, so they <b>touch</b>.`; }
        else why = 'At least one pair is on the same side, and no end lies on the other segment. They <b>do not meet</b>.';
      }
      F.push({ mood: ans ? 'happy' : 'sad', fx: ans ? 'rain' : 'shake', msg: why, vars: { meet: ans ? 'yes' : 'no' }, layers: pic(ans ? { 1: 'yes', 2: 'yes', 3: 'yes', 4: 'yes' } : {}, { '1-2': ans ? 'yes' : 'no', '3-4': ans ? 'yes' : 'no' }) });
      return F;
    }
  });

  /* ---------- shoelace ---------- */
  const gcd = (a, b) => (b === 0 ? a : gcd(b, a % b));
  D.geoshoe = el => PK.widget(el, {
    title: 'Lace up the corners', sub: 'Walk the corners in order around the shape. Each edge adds x₁y₂ − x₂y₁. Half the total is the area.',
    inputs: [{ k: 'p', label: 'Corners (x, y pairs in order)', type: 'list', val: '1, 1,  7, 1,  7, 5,  4, 8,  1, 5', w: 260 }],
    random: () => { const cx = rnd(3, 6), cy = rnd(3, 6), n = rnd(3, 6), out = []; for (let i = 0; i < n; i++) { const ang = (i / n) * 2 * Math.PI + Math.random() * 0.4, rr = rnd(2, 3); const q = [Math.min(N, Math.max(0, Math.round(cx + rr * Math.cos(ang)))), Math.min(N, Math.max(0, Math.round(cy + rr * Math.sin(ang))))]; if (!out.some(o => o[0] === q[0] && o[1] === q[1])) out.push(q); } return { p: out.length >= 3 ? flat(out) : '1, 1,  7, 1,  7, 5,  4, 8,  1, 5' }; },
    check: v => { const p = pairs(v.p); return okPts(p, 3, 8) && distinct(p) ? '' : 'Give 3 to 8 different corners as x, y pairs with whole numbers from 0 to 9.'; },
    frames: ({ p }) => {
      const pts = pairs(p), n = pts.length, F = [], terms = [];
      const nodes = pts.map((q, i) => [String(i), q[0], q[1], String.fromCharCode(65 + i)]);
      const ed = pts.map((_, i) => [String(i), String((i + 1) % n)]);
      let sum = 0;
      const pic = (ncls = {}, ecls = {}) => [plane('The shape', nodes, ed, ncls, ecls), { t: 'row', label: 'x₁y₂ − x₂y₁ for each edge', cells: terms.length ? terms.slice() : [''], cls: terms.length ? { [terms.length - 1]: 'look' } : {}, idx: false }];
      F.push({ mood: 'think', msg: `${n} corners, from ${nodes.map(x => x[3]).join(', ')} and back to A.`, vars: { sum: 0 }, layers: pic() });
      for (let i = 0; i < n; i++) {
        const a = pts[i], b = pts[(i + 1) % n], v = a[0] * b[1] - b[0] * a[1];
        sum += v; terms.push(v);
        F.push({ mood: 'work', msg: `Edge ${nodes[i][3]}→${nodes[(i + 1) % n][3]}: ${a[0]} × ${b[1]} − ${b[0]} × ${a[1]} = ${v}. Running total ${sum}.`, vars: { sum }, layers: pic({ [i]: 'look', [(i + 1) % n]: 'look' }, { [i + '-' + ((i + 1) % n)]: 'cur' }) });
      }
      const A2 = Math.abs(sum), B = pts.reduce((s, a, i) => { const b = pts[(i + 1) % n]; return s + gcd(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])); }, 0);
      const ok = A2 > 0;
      F.push({ mood: 'happy', msg: ok ? `Total ${sum}, so the area is |${sum}| ÷ 2 = <b>${A2 / 2}</b>. The corners go ${sum > 0 ? 'counterclockwise' : 'clockwise'}.` : 'The total is 0, so the corners all lie on one line.', vars: { sum, area: A2 / 2 }, layers: pic() });
      if (ok) F.push({ mood: 'wow', fx: 'rain', msg: `Pick's theorem: B = ${B} grid points on the edges, so the inside has I = ${A2 / 2} − ${B / 2} + 1 = <b>${(A2 - B + 2) / 2}</b> grid points.`, vars: { area: A2 / 2, B, I: (A2 - B + 2) / 2 }, layers: pic(Object.fromEntries(pts.map((_, i) => [i, 'yes'])), Object.fromEntries(pts.map((_, i) => [i + '-' + ((i + 1) % n), 'yes']))) });
      return F;
    }
  });

  /* ---------- point in polygon ---------- */
  D.geopip = el => PK.widget(el, {
    title: 'Shoot a ray to the right', sub: 'Count how many edges the ray crosses. Odd means inside, even means outside.',
    inputs: [{ k: 'p', label: 'Polygon corners', type: 'list', val: '1, 1,  8, 1,  8, 8,  5, 4,  1, 8', w: 240 }, { k: 'q', label: 'Point', type: 'list', val: '5, 6', w: 70 }],
    random: () => { const c = ['1,1', '8,1', '8,8', '5,4', '1,8']; let q; do { q = `${rnd(0, 8)},${rnd(0, 9)}`; } while (c.includes(q)); return { p: '1, 1,  8, 1,  8, 8,  5, 4,  1, 8', q: q.replace(',', ', ') }; },
    check: v => { const p = pairs(v.p), q = pairs(v.q); return okPts(p, 3, 8) && okPts(q, 1, 1) && distinct(p.concat(q)) && q[0][0] <= 8 ? '' : 'Give 3 to 8 different corners and one point that is not a corner, whole numbers from 0 to 9 (the point\'s x at most 8).'; },
    frames: ({ p, q }) => {
      const pts = pairs(p), n = pts.length, Q = pairs(q)[0], F = [];
      const nodes = pts.map((c, i) => [String(i), c[0], c[1], String.fromCharCode(65 + i)]).concat([['P', Q[0], Q[1], 'P'], ['R', 9.6, Q[1], '→']]);
      const ed = pts.map((_, i) => [String(i), String((i + 1) % n)]).concat([['P', 'R']]);
      const hits = {};
      const pic = (ncls = {}, ecls = {}) => [plane('Polygon and the ray from P', nodes, ed, Object.assign({ P: 'sel' }, ncls), Object.assign({ 'P-R': 'look' }, hits, ecls), 22)];
      F.push({ mood: 'think', msg: `P is ${fmt(Q)}. Draw a ray from P straight to the right and check each edge.`, vars: { crossings: 0 }, layers: pic() });
      let inside = false, count = 0;
      for (let i = 0; i < n; i++) {
        const a = pts[i], b = pts[(i + 1) % n], key = i + '-' + ((i + 1) % n), nm = `${String.fromCharCode(65 + i)}${String.fromCharCode(65 + (i + 1) % n)}`;
        if (cross(a, b, Q) === 0 && Math.min(a[0], b[0]) <= Q[0] && Q[0] <= Math.max(a[0], b[0]) && Math.min(a[1], b[1]) <= Q[1] && Q[1] <= Math.max(a[1], b[1])) {
          F.push({ mood: 'wow', fx: 'rain', msg: `P lies exactly on edge ${nm}, so it is <b>on the edge</b>.`, vars: { answer: 'on the edge' }, layers: pic({ P: 'win' }, { [key]: 'yes' }) });
          return F;
        }
        if ((a[1] > Q[1]) !== (b[1] > Q[1])) {
          const x = a[0] + (Q[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]);
          if (Q[0] < x) { inside = !inside; count++; hits[key] = 'yes'; F.push({ mood: 'happy', msg: `Edge ${nm} crosses the height of P at x = ${+x.toFixed(2)}, to the right of P. Crossing number ${count}.`, vars: { crossings: count }, layers: pic({}, { [key]: 'yes' }) }); }
          else { hits[key] = 'done'; F.push({ mood: 'look', msg: `Edge ${nm} meets the height of P at x = ${+x.toFixed(2)}, which is to the left of P. Not on the ray.`, vars: { crossings: count }, layers: pic({}, { [key]: 'no' }) }); }
        } else { F.push({ mood: 'look', msg: `Edge ${nm} stays ${Math.min(a[1], b[1]) > Q[1] ? 'above' : 'below'} the ray${a[1] === Q[1] || b[1] === Q[1] ? ' (a corner at the same height counts only from one side)' : ''}. Skip.`, vars: { crossings: count }, layers: pic({}, { [key]: 'cur' }) }); }
      }
      F.push({ mood: inside ? 'wow' : 'sad', fx: inside ? 'rain' : 'shake', msg: `${count} crossing${count === 1 ? '' : 's'}, which is ${count % 2 ? 'odd' : 'even'}, so P is <b>${inside ? 'inside' : 'outside'}</b>.`, vars: { crossings: count, answer: inside ? 'inside' : 'outside' }, layers: pic({ P: inside ? 'yes' : 'no' }) });
      return F;
    }
  });

  /* ---------- convex hull ---------- */
  D.geohull = el => PK.widget(el, {
    title: 'Build the lower half, then the upper half', sub: 'Points are sorted left to right. Pop the top of the chain while it does not make a left turn.',
    inputs: [{ k: 'p', label: 'Points (x, y pairs)', type: 'list', val: '0, 0,  2, 1,  4, 0,  3, 2,  4, 4,  1, 3,  0, 4,  2, 2,  2, 5', w: 280 }],
    random: () => ({ p: flat(randPts(rnd(6, 9))) }),
    check: v => { const p = pairs(v.p); return okPts(p, 3, 10) && distinct(p) ? '' : 'Give 3 to 10 different points as x, y pairs with whole numbers from 0 to 9.'; },
    frames: ({ p }) => {
      const pts = pairs(p).sort((a, b) => a[0] - b[0] || a[1] - b[1]), n = pts.length, F = [];
      const nodes = pts.map((c, i) => [String(i), c[0], c[1], String(i + 1)]);
      const chainEdges = ch => ch.slice(1).map((v, k) => [String(ch[k]), String(v)]);
      const pic = (chains, ncls = {}, ecls = {}) => [plane('Points numbered in sorted order', nodes, chains.flatMap(chainEdges), ncls, ecls)];
      F.push({ mood: 'think', msg: 'The points are numbered from left to right (bottom to top on ties).', vars: {}, layers: pic([]) });
      const build = (order, label, done) => {
        const ch = [];
        for (const i of order) {
          while (ch.length >= 2 && cross(pts[ch[ch.length - 2]], pts[ch[ch.length - 1]], pts[i]) <= 0) {
            const gone = ch.pop();
            F.push({ mood: 'look', msg: `${label}: ${ch[ch.length - 1] + 1} → ${gone + 1} → ${i + 1} is not a left turn, so point ${gone + 1} is inside. Pop it.`, vars: { [label]: ch.map(x => x + 1).join(' ') }, layers: pic([...done, ch.concat([i])], { [gone]: 'no', [i]: 'look' }) });
          }
          ch.push(i);
          F.push({ mood: 'work', msg: `${label}: add point ${i + 1}.`, vars: { [label]: ch.map(x => x + 1).join(' ') }, layers: pic([...done, ch], { [i]: 'look' }) });
        }
        return ch;
      };
      const lower = build(pts.map((_, i) => i), 'lower', []);
      const upper = build(pts.map((_, i) => n - 1 - i), 'upper', [lower]);
      const hull = lower.slice(0, -1).concat(upper.slice(0, -1));
      const ring = hull.concat([hull[0]]);
      F.push({ mood: 'wow', fx: 'rain', msg: `Joined: the hull is ${hull.map(x => x + 1).join(', ')}. ${hull.length} of ${n} points are on the rubber band.`, vars: { hull: hull.length }, layers: pic([ring], Object.fromEntries(hull.map(x => [x, 'yes'])), Object.fromEntries(ring.slice(1).map((v, k) => [ring[k] + '-' + v, 'yes']))) });
      return F;
    }
  });

  /* ---------- closest pair ---------- */
  D.geoclose = el => PK.widget(el, {
    title: 'Sweep left to right and keep a window', sub: 'Points further left than the best distance leave the window. The new point is compared only with the window.',
    inputs: [{ k: 'p', label: 'Points (x, y pairs)', type: 'list', val: '1, 8,  2, 2,  4, 4,  5, 1,  7, 6,  8, 9,  9, 7', w: 260 }],
    random: () => ({ p: flat(randPts(rnd(5, 8))) }),
    check: v => { const p = pairs(v.p); return okPts(p, 2, 9) && distinct(p) ? '' : 'Give 2 to 9 different points as x, y pairs with whole numbers from 0 to 9.'; },
    frames: ({ p }) => {
      const pts = pairs(p).sort((a, b) => a[0] - b[0] || a[1] - b[1]), n = pts.length, F = [];
      const nodes = pts.map((c, i) => [String(i), c[0], c[1], String(i + 1)]);
      let best = Infinity, pair = null, left = 0, checks = 0;
      const pic = (extra = [], ncls = {}, ecls = {}) => {
        const nc = {};
        for (let k = 0; k < n; k++) if (k < left) nc[k] = 'done';
        const ed = (pair ? [[String(pair[0]), String(pair[1])]] : []).concat(extra);
        return [plane('Points numbered from left to right', nodes, ed, Object.assign(nc, ncls), Object.assign(pair ? { [pair[0] + '-' + pair[1]]: 'yes' } : {}, ecls))];
      };
      F.push({ mood: 'think', msg: 'Sort by x. The best distance starts at infinity, so the window holds everything so far.', vars: { best: '∞' }, layers: pic() });
      for (let i = 0; i < n; i++) {
        const before = left;
        while ((pts[i][0] - pts[left][0]) ** 2 >= best) left++;
        if (left > before) F.push({ mood: 'look', msg: `Point ${i + 1}: points ${Array.from({ length: left - before }, (_, k) => before + k + 1).join(', ')} are at least √${best} to the left, so they leave the window.`, vars: { best: best === Infinity ? '∞' : best, window: i - left }, layers: pic([], { [i]: 'sel' }) });
        for (let j = left; j < i; j++) {
          const d = (pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2;
          checks++;
          const better = d < best;
          if (better) { best = d; pair = [j, i]; }
          F.push({ mood: better ? 'happy' : 'work', msg: `Compare ${j + 1} and ${i + 1}: distance squared ${d}.${better ? ' <b>New best.</b>' : ''}`, vars: { best, checks }, layers: pic(better ? [] : [[String(j), String(i)]], { [i]: 'sel', [j]: 'look' }, better ? {} : { [j + '-' + i]: 'look' }) });
        }
      }
      F.push({ mood: 'wow', fx: 'rain', msg: `Closest pair: points ${pair[0] + 1} ${fmt(pts[pair[0]])} and ${pair[1] + 1} ${fmt(pts[pair[1]])}, distance √${best} ≈ ${Math.sqrt(best).toFixed(3)}. ${checks} checks instead of ${n * (n - 1) / 2}.`, vars: { best, checks }, layers: pic([], { [pair[0]]: 'win', [pair[1]]: 'win' }) });
      return F;
    }
  });
})();
'''

INFO = {
    'title': 'Whole number geometry with one trick',
    'panels': [
        {'s': [['e', '↪️'], ['t', 'cross > 0', {'b': 1}]], 'h': 'Orientation', 't': 'Left, right or straight.', 'more': 'No division.'},
        {'s': [['e', '👟'], ['t', '½|Σ x₁y₂ − x₂y₁|', {'b': 1}]], 'h': 'Shoelace', 't': 'Area from corners.', 'more': 'Pick counts points.'},
        {'s': [['e', '📍'], ['t', 'odd = inside', {'b': 1}]], 'h': 'Ray casting', 't': 'Count the crossings.', 'more': 'Any simple polygon.'},
        {'s': [['e', '🪢'], ['t', 'O(n log n)', {'b': 1}]], 'h': 'Convex hull', 't': 'Monotone chain.', 'more': 'Pop non left turns.'},
    ],
    'remember': 'Almost every geometry question comes down to the sign of a cross product. Keep coordinates whole, compare squared distances, and leave square roots and division to the very end.',
}

REAL = [
    ['🗺️', 'Maps and delivery zones', 'Map software checks whether an address is inside a delivery area or a postcode boundary with point in polygon tests.'],
    ['🎮', 'Games and physics', 'Game engines use cross products and convex hulls to find which way a character turns and whether two objects collide.'],
    ['✈️', 'Air traffic and robots', 'Closest pair searches warn when two planes come too close, and robots plan paths around obstacles drawn as polygons.'],
]

SAY = [
    {'id': 'top', 'h': 'Welcome', 'en': 'Welcome to computational geometry. You will tell left from right with the cross product, test if segments cross, measure areas with the shoelace formula, find if a point is inside a shape, wrap points with a convex hull, and find the closest pair with a sweep line.'},
    {'id': 'cross-product', 'h': 'Cross product', 'en': 'The cross product of the arrows A to B and A to C is one number. Positive means a left turn, negative a right turn, and zero means a straight line. It needs no division, so whole numbers stay exact.'},
    {'id': 'segment-intersection', 'h': 'Segments', 'en': 'Two segments cross when each one has its ends on opposite sides of the other. Each side test is a cross product. A zero means an end lies on the other line, so check whether it sits between the ends.'},
    {'id': 'polygon-area', 'h': 'Shoelace', 'en': 'Walk around the corners and add x one times y two minus x two times y one for every edge. Half of the total is the area. Pick\'s theorem then counts the grid points inside.'},
    {'id': 'point-in-polygon', 'h': 'Point in polygon', 'en': 'Shoot a ray from the point to the right and count how many edges it crosses. An odd count means inside, an even count means outside.'},
    {'id': 'convex-hull', 'h': 'Convex hull', 'en': 'Sort the points from left to right. Build the lower half with a stack, popping while the turn is not to the left. Do the same from right to left for the upper half, and join them.'},
    {'id': 'closest-pair', 'h': 'Closest pair', 'en': 'Sweep from left to right with the best distance so far. Points too far to the left leave the window, and each new point is compared only with the points still in it.'},
    {'id': 'leetcode', 'h': 'LeetCode', 'en': 'This chapter comes with eight LeetCode geometry problems, from checking a straight line to placing a dartboard. Each one is solved in Python, JavaScript, Java and TypeScript, and you can replay every line.'},
    {'id': 'practice', 'h': 'Practice', 'en': 'Time to practise. Draw the points on paper first, keep every number whole as long as you can, and reach for the cross product before slopes or angles.'},
]

QUIZ = [
    {'lv': 'e', 'q': 'The cross product of A→B and A→C is positive. What does that mean?', 'o': ['C is on the right', 'C is on the left, a counterclockwise turn', 'A, B and C are on one line', 'C is far away'], 'a': 1, 'hint': 'Positive is counterclockwise.', 'why': 'A positive cross product means a left turn from A→B towards C.'},
    {'lv': 'e', 'q': 'What is the area of the triangle (0, 0), (4, 0), (0, 3)?', 'o': ['12', '6', '7', '3.5'], 'a': 1, 'hint': 'Half of base times height.', 'why': 'The cross product is 12, and half of it is 6.'},
    {'lv': 'e', 'q': 'A ray from a point crosses the polygon boundary 3 times. Where is the point?', 'o': ['Outside', 'Inside', 'On the edge', 'It depends on the ray length'], 'a': 1, 'hint': 'Odd or even.', 'why': 'An odd number of crossings means inside.'},
    {'lv': 'e', 'q': 'Why compare squared distances instead of distances?', 'o': ['They are bigger', 'They avoid square roots, so whole numbers stay exact', 'They are required by Java', 'They are faster to print'], 'a': 1, 'hint': 'Which is larger: √a or √b, if a &lt; b?', 'why': 'Squaring keeps the order the same and avoids rounding errors from square roots.'},
    {'lv': 'm', 'q': 'cross(A, B, C) = 0. What do you know?', 'o': ['C is A', 'A, B and C lie on one straight line', 'The turn is to the right', 'The triangle is very large'], 'a': 1, 'hint': 'Zero area.', 'why': 'A zero cross product means the triangle has no area, so the points are collinear.'},
    {'lv': 'm', 'q': 'When do segments P1P2 and P3P4 properly cross?', 'o': ['When they have the same length', 'When P1, P2 are on opposite sides of P3P4 and P3, P4 are on opposite sides of P1P2', 'When P1 is left of P3', 'When they are parallel'], 'a': 1, 'hint': 'Both tests are needed.', 'why': 'One test alone allows a segment that stops short of the other.'},
    {'lv': 'm', 'q': 'In the monotone chain, when is the top of the stack popped?', 'o': ['When the new point is higher', 'When the last two points and the new point do not make a left turn', 'Always', 'When the stack has 3 points'], 'a': 1, 'hint': 'A point inside the band is not needed.', 'why': 'A right turn or straight line means the middle point is not a corner of the hull.'},
    {'lv': 'm', 'q': 'How many grid points lie on the edge from (0, 0) to (6, 4), counting one end?', 'o': ['6', '2', '4', '10'], 'a': 1, 'hint': 'gcd(6, 4).', 'why': 'gcd(6, 4) = 2, so the edge passes through (0,0), (3,2) and reaches (6,4): two steps.'},
    {'lv': 'h', 'q': 'What does the shoelace total tell you when it is negative?', 'o': ['The shape has no area', 'The corners go clockwise', 'There is a bug', 'The shape has a hole'], 'a': 1, 'hint': 'The sign follows the direction.', 'why': 'Counterclockwise corners give a positive total and clockwise corners a negative one.'},
    {'lv': 'h', 'q': 'A polygon has area 10 and 8 grid points on its boundary. How many grid points are inside?', 'o': ['5', '7', '6', '3'], 'a': 1, 'hint': 'I = A − B/2 + 1.', 'why': '10 − 4 + 1 = 7.'},
    {'lv': 'h', 'q': 'What does this print?', 'code': 'def cross(o, a, b):\n    return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])\nprint(cross((0, 0), (2, 2), (4, 1)))', 'o': ['6', '-6', '0', '2'], 'a': 1, 'hint': '2×1 − 2×4.', 'why': '2 − 8 = −6, a right turn.'},
    {'lv': 'h', 'q': 'Why does ray casting count an edge only when it goes from below the point to above it?', 'o': ['To be faster', 'So a corner exactly at the point\'s height is counted once, not twice', 'Because horizontal edges are longer', 'To skip the first edge'], 'a': 1, 'hint': 'Two edges meet at every corner.', 'why': 'The half open rule (one end strictly above) means each corner belongs to exactly one of its two edges.'},
    {'lv': 'x', 'q': 'Why can no comparison based convex hull algorithm beat O(n log n) in general?', 'o': ['Cross products are slow', 'Sorting numbers can be turned into a hull problem', 'Hulls have n log n points', 'It can, with hashing'], 'a': 1, 'hint': 'Put each number x on the curve y = x².', 'why': 'All points (x, x²) are on the hull, in sorted order, so a faster hull would sort faster than possible.'},
    {'lv': 'x', 'q': 'In Max Points on a Line, why store directions as reduced (dx, dy) pairs instead of slopes like dy / dx?', 'o': ['Pairs are shorter', 'Decimal slopes can round differently, and vertical lines would divide by zero', 'Hash maps need pairs', 'Slopes are always wrong'], 'a': 1, 'hint': 'Think of 1/3 as a decimal.', 'why': 'Dividing by the gcd gives an exact, unique key for each direction.'},
    {'lv': 'x', 'q': 'Rectangle Area II sweeps strips between neighbouring x edges. Why is the covered height the same across a whole strip?', 'o': ['All rectangles are squares', 'No rectangle starts or ends inside the strip', 'The strip is very thin', 'Heights are averaged'], 'a': 1, 'hint': 'Where can a rectangle start?', 'why': 'Every left and right edge is a strip boundary, so the set of covering rectangles cannot change inside a strip.'},
    {'lv': 'x', 'q': 'Two darts are 6 apart and the board radius is 5. How far from their midpoint is each possible centre?', 'o': ['5', '4', '3', '√34'], 'a': 1, 'hint': '√(r² − (d/2)²).', 'why': '√(25 − 9) = 4.'},
]

CALC = [
    {'lv': 'e', 'q': 'cross((0, 0), (3, 1), (1, 2)) = ?', 'ans': '5', 'hint': '3 × 2 − 1 × 1.', 'steps': ['<span class="eq">3 × 2 − 1 × 1 = 5</span>', 'Positive, so a left turn.']},
    {'lv': 'e', 'q': 'What is the area of the rectangle with corners (1, 1), (6, 1), (6, 4), (1, 4)?', 'ans': '15', 'hint': '5 wide and 3 high.', 'steps': ['<span class="eq">5 × 3 = 15</span>']},
    {'lv': 'm', 'q': 'Shoelace area of (0, 0), (4, 0), (4, 4), (2, 6), (0, 4)?', 'ans': '20', 'hint': 'Terms: 0, 16, 16, 8, 0.', 'steps': ['Sum = 0 + 16 + (4×6 − 2×4) + (2×4 − 0×6) + 0 = 40.', '<span class="eq">40 ÷ 2 = 20</span>']},
    {'lv': 'm', 'q': 'How many grid points are on the boundary of the triangle (0, 0), (6, 0), (0, 4)?', 'ans': '12', 'hint': 'gcd of each edge.', 'steps': ['gcd(6, 0) = 6, gcd(6, 4) = 2, gcd(0, 4) = 4.', '<span class="eq">6 + 2 + 4 = 12</span>']},
    {'lv': 'h', 'q': 'Using Pick\'s theorem, how many grid points are strictly inside that triangle?', 'ans': '7', 'hint': 'A = 12, B = 12.', 'steps': ['<span class="eq">I = A − B/2 + 1 = 12 − 6 + 1 = 7</span>']},
    {'lv': 'h', 'q': 'Points (1, 1), (4, 5), (6, 2). What is the squared distance of the closest pair?', 'ans': '13', 'hint': 'Check all three pairs.', 'steps': ['(1,1)-(4,5): 9 + 16 = 25.', '(4,5)-(6,2): 4 + 9 = 13.', '(1,1)-(6,2): 25 + 1 = 26.']},
    {'lv': 'x', 'q': 'Rectangles [0,0,2,2] and [1,1,3,3]. What area do they cover together?', 'ans': '7', 'hint': 'Overlap is 1 by 1.', 'steps': ['<span class="eq">4 + 4 − 1 = 7</span>']},
    {'lv': 'x', 'q': 'Darts at (0, 0) and (6, 0), radius 5. Give the y value of the centre above the line.', 'ans': '4', 'hint': 'The midpoint is (3, 0).', 'steps': ['<span class="eq">h = √(25 − 9) = 4</span>', 'Centre (3, 4).']},
]

TALK = {
    'cross-product': 'Imagine walking from point A to point B, and then looking at a third point C. Is C on your left, on your right, or straight ahead? Almost every geometry question comes down to this one test. Make two arrows, one from A to B and one from A to C. Multiply the x of the first by the y of the second, and take away the y of the first times the x of the second. The result is the cross product. If it is positive, C is on your left and the three points turn counterclockwise. If it is negative, C is on your right. If it is zero, all three points sit on one straight line. There is no division and no square root, so with whole number points the answer is exact. Its size is also twice the area of the triangle.',
    'segment-intersection': 'Two roads are drawn on a map as straight segments, and we want to know if they meet. Here is the idea. Stand on segment two and look at the two ends of segment one. If one end is on the left and the other is on the right, segment one stretches across the line of segment two. Now swap roles and do the same from segment one. If both tests say opposite sides, the segments really cross. Each side test is just a cross product, so we need four of them. There is one special case. If a cross product is zero, an end point lies exactly on the other line. Then we check whether it is between the ends of the other segment. That catches roads that only touch at a corner, like a T junction.',
    'polygon-area': 'A farmer knows the corners of a field and wants its area. Walk around the corners in order. For each edge, multiply the first x by the second y, take away the second x times the first y, and add it to a running total. When you get back to the start, half of the total, ignoring its sign, is the area. Writing the coordinates in two columns and multiplying diagonally looks like lacing a shoe, so it is called the shoelace formula. The sign of the total even tells you the direction: positive for counterclockwise. If the corners are whole numbers, Pick\'s theorem goes further. Count the grid points on the edges using the gcd of each edge\'s steps. Then the inside points equal the area minus half the boundary points plus one.',
    'point-in-polygon': 'A food delivery app must decide if your home is inside its service area, which is drawn as a polygon. Here is a lovely trick. From your home, draw a ray straight to the right, forever. Each time the ray crosses the boundary, you switch from inside to outside or back again. Far away to the right you are definitely outside. So if the ray crosses an odd number of edges, you started inside, and if it crosses an even number, you started outside. This is called ray casting. To be careful at corners, count an edge only when one end is above the point and the other end is not. Then a corner exactly at your height is counted once. Before all that, we check if the point lies right on an edge.',
    'convex-hull': 'Hammer some nails into a board, stretch a rubber band around all of them, and let go. The shape it snaps to is called the convex hull. Andrew\'s monotone chain finds it like this. Sort the points from left to right. Now build the lower half of the band with a stack. For each new point, look at the last two points on the stack together with the new one. If they do not make a left turn, the middle point would sit inside the band, so pop it and check again. Then push the new point. After the lower half, do exactly the same from right to left to build the upper half, and join the two. Sorting takes n log n time, and every point is pushed and popped at most once.',
    'closest-pair': 'An air traffic screen wants to find the two planes closest to each other. Checking every pair works, but with many planes that is slow. A sweep line does better. Sort the points from left to right and keep the best distance found so far. As the sweep reaches each new point, any point that is further to the left than the best distance can never beat it, so it leaves the window for good. The new point is then compared only with the points still in the window. We compare squared distances, so we stay with whole numbers and take a square root only at the very end. For points that are spread out, the window stays small. A fully guaranteed version keeps the window sorted by height, or uses divide and conquer.',
    'leetcode': 'Here are eight LeetCode geometry problems for this chapter. The easy ones are checking if points lie on a straight line, using a zero cross product, and rectangle overlap, which compares the x ranges and the y ranges. The medium ones are valid square, which sorts the six squared distances, and rectangle area, which adds both areas and takes away the overlap once. The hard ones are max points on a line, which groups directions after dividing by the gcd, and erect the fence, a convex hull that keeps points lying on straight edges. The expert ones are rectangle area two, a sweep line over vertical strips, and the dartboard problem, which tries every circle passing through two darts. Every solution comes in Python, JavaScript, Java and TypeScript, and you can replay each one line by line.',
}

T = t.finish({
    'slug': 'geometry', 'title': 'Computational Geometry', 'short': 'Geometry', 'emoji': '📐', 'topic': 'geometry', 'prefix': 'dsageo',
    'module': ('🚀', 'Expert topics'),
    'lead': 'Solve geometry with whole numbers and one trick, the cross product. Tell left from right, test if segments cross, measure areas with the shoelace formula, check if a point is inside a shape, wrap points in a convex hull, and find the closest pair with a sweep line.',
    'desc': 'Computational geometry for DSA and coding interviews: cross product and orientation, segment intersection, shoelace formula and Pick\'s theorem, point in polygon by ray casting, monotone chain convex hull and closest pair with a sweep line, with LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'minutes': 25,
    'summary': 'Cross product and orientation, segment intersection, shoelace area and Pick\'s theorem, ray casting point in polygon, monotone chain convex hull and closest pair with a sweep line. Eight LeetCode problems in Python, JavaScript, Java and TypeScript.',
    'keywords': ['computational geometry', 'cross product', 'orientation', 'ccw', 'segment intersection', 'shoelace formula', 'polygon area', 'picks theorem', 'point in polygon', 'ray casting', 'convex hull', 'monotone chain', 'graham scan', 'closest pair', 'sweep line', 'max points on a line', 'erect the fence', 'rectangle area'],
    'added': '2026-12-14',
    'parts': PARTS, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'talk': TALK,
    'viz': VIZ_JS, 'css': '',
    'prev': ('design-structures', 'design-structures', '🛠️ Design structures'),
    'next': ('hard-problems', 'hard-problems', '🎲 Hard problems'),
})
