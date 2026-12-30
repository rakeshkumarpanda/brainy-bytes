//== starter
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
//== solution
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
  const ring: Point[] = [];
  for (const [machine, n] of Object.entries(weights)) {
    for (let i = 0; i < n; i++) ring.push([place(`${machine}-${i}`), machine]);
  }
  return ring.sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1));
}

function owners(ring: Point[], key: string, copies: number): string[] {
  const at = place(key);
  const start = Math.max(ring.findIndex(([p]) => p >= at), 0);     // -1 means: over the top, to the first one
  const found: string[] = [];
  for (let step = 0; step < ring.length && found.length < copies; step++) {
    const machine = ring[(start + step) % ring.length][1];
    if (!found.includes(machine)) found.push(machine);
  }
  return found;
}
//== tests
build({ a: 3, b: 5 }).length
((ring: Point[]) => ring.every((point, i) => i === 0 || ring[i - 1][0] <= point[0]))(build({ a: 2, b: 1 }))
owners([[100, "a"], [400, "b"], [900, "c"]], "x", 1)[0] === (place("x") <= 100 || place("x") > 900 ? "a" : place("x") <= 400 ? "b" : "c")
owners(build({ a: 4, b: 4, c: 4 }), "user", 3).sort()
owners(build({ a: 4, b: 4 }), "user", 3).sort()
owners([[place("k"), "here"], [999, "last"]], "k", 1)
