// 8.1 URL shortener and pastebin
// Assignment: Numbers to codes and back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-base62.ts (Node.js 22.18 or newer).

const LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

function encode(n: number): string {
  let out = "";
  do {
    out = LETTERS[n % 62] + out;
    n = Math.floor(n / 62);            // not a bit operator: they cut a number to 32 bits
  } while (n > 0);
  return out;
}

function decode(code: string): number | null {
  if (code === "" || [...code].some((c) => !LETTERS.includes(c))) return null;
  let n = 0;
  for (const c of code) n = n * 62 + LETTERS.indexOf(c);
  return n;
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
