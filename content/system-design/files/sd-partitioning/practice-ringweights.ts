// 3.6 Partitioning and sharding
// Assignment: A hash ring with weights. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-ringweights.ts (Node.js 22.18 or newer).

type Point = [number, string];              // a place on the ring and the machine that stands there

function place(text: string): number {      // the check number CRC-32, then the remainder by 1000
  let crc = ~0;
  for (const letter of text) {
    crc ^= letter.charCodeAt(0);
    for (let bit = 0; bit < 8; bit++) crc = crc & 1 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
  }
  return (~crc >>> 0) % 1000;
}

function build(weights: Record<string, number>): Point[] {
  // your code here
  return [];
}

function owners(ring: Point[], key: string, copies: number): string[] {
  // your code here
  return [];
}

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("build({ a: 3, b: 5 }).length", "8", () => build({ a: 3, b: 5 }).length);
  await bbCheck("((ring: Point[]) => ring.every((point, i) => i === 0 || ring[i - 1][0] <= point[0]))(build({ a: 2, b: 1 }))", "true", () => ((ring: Point[]) => ring.every((point, i) => i === 0 || ring[i - 1][0] <= point[0]))(build({ a: 2, b: 1 })));
  await bbCheck("owners([[100, \"a\"], [400, \"b\"], [900, \"c\"]], \"x\", 1)[0] === (place(\"x\") <= 100 || place(\"x\") > 900 ? \"a\" : place(\"x\") <= 400 ? \"b\" : \"c\")", "true", () => owners([[100, "a"], [400, "b"], [900, "c"]], "x", 1)[0] === (place("x") <= 100 || place("x") > 900 ? "a" : place("x") <= 400 ? "b" : "c"));
  await bbCheck("owners(build({ a: 4, b: 4, c: 4 }), \"user\", 3).sort()", "[\"a\",\"b\",\"c\"]", () => owners(build({ a: 4, b: 4, c: 4 }), "user", 3).sort());
  await bbCheck("owners(build({ a: 4, b: 4 }), \"user\", 3).sort()", "[\"a\",\"b\"]", () => owners(build({ a: 4, b: 4 }), "user", 3).sort());
  await bbCheck("owners([[place(\"k\"), \"here\"], [999, \"last\"]], \"k\", 1)", "[\"here\"]", () => owners([[place("k"), "here"], [999, "last"]], "k", 1));
}
bbMain();
