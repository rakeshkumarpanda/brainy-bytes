//== starter
const LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

function encode(n: number): string {
  // your code here
  return "";
}

function decode(code: string): number | null {
  // your code here. Return null where the task says None
  return null;
}
//== solution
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
//== tests
encode(125)
encode(0)
decode("21")
decode(encode(6000000000)) === 6000000000
decode("a-b")
decode("")
