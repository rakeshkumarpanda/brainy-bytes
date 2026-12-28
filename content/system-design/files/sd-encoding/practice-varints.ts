// 3.4 Encoding and schema evolution
// Assignment: Varints in both directions. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-varints.ts (Node.js 22.18 or newer).

function encode(numbers: number[]): Uint8Array {
  // your code here
  return new Uint8Array();
}

function decode(data: Uint8Array): number[] {
  // your code here. Throw an Error if the data ends inside a number
  return [];
}

// writes the bytes as text for the tests
const hex = (data: Uint8Array) => [...data].map((byte) => byte.toString(16).padStart(2, "0")).join("");

function safe(data: Uint8Array): number[] | string {
  try {
    return decode(data);
  } catch {
    return "broken";
  }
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
  await bbCheck("hex(encode([150]))", "\"9601\"", () => hex(encode([150])));
  await bbCheck("hex(encode([0, 127, 128]))", "\"007f8001\"", () => hex(encode([0, 127, 128])));
  await bbCheck("decode(encode([5, 300, 2_000_000, 0]))", "[5,300,2000000,0]", () => decode(encode([5, 300, 2_000_000, 0])));
  await bbCheck("safe(Uint8Array.of(0x96))", "\"broken\"", () => safe(Uint8Array.of(0x96)));
  await bbCheck("decode(new Uint8Array())", "[]", () => decode(new Uint8Array()));
}
bbMain();
