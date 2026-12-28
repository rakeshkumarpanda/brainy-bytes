// 8.1 URL shortener and pastebin
// Assignment: Numbers to codes and back. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-base62.ts (Node.js 22.18 or newer).

const LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

function encode(n: number): string {
  // your code here
  return "";
}

function decode(code: string): number | null {
  // your code here. Return null where the task says None
  return null;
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
  await bbCheck("encode(125)", "\"21\"", () => encode(125));
  await bbCheck("encode(0)", "\"0\"", () => encode(0));
  await bbCheck("decode(\"21\")", "125", () => decode("21"));
  await bbCheck("decode(encode(6000000000)) === 6000000000", "true", () => decode(encode(6000000000)) === 6000000000);
  await bbCheck("decode(\"a-b\")", "null", () => decode("a-b"));
  await bbCheck("decode(\"\")", "null", () => decode(""));
}
bbMain();
