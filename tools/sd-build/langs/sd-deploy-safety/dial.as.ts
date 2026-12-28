//== starter
type Rule = { percent?: number; always?: string[]; never?: string[] };

/** The number of a user from 0 to 99, ready for use. */
function bucket(flag: string, user: string): number {
  return sha256(`${flag}:${user}`).reduce((rest, word) => (rest * 2 ** 32 + word) % 100, 0);
}

/** SHA-256 for texts of up to 55 letters. In a real program the module node:crypto does this. */
function sha256(text: string): number[] {
  const primes: number[] = [];
  for (let n = 2; primes.length < 64; n++) if (primes.every(p => n % p)) primes.push(n);
  const turn = (word: number, bits: number) => word >>> bits | word << (32 - bits);
  const w: number[] = Array(64).fill(0);
  [...text, "\x80"].forEach((letter, i) => { w[i >> 2] |= letter.charCodeAt(0) << (24 - i % 4 * 8); });
  w[15] = text.length * 8;
  for (let i = 16; i < 64; i++) {
    const a = w[i - 15], b = w[i - 2];
    w[i] = w[i - 16] + w[i - 7] + (turn(a, 7) ^ turn(a, 18) ^ a >>> 3) + (turn(b, 17) ^ turn(b, 19) ^ b >>> 10) | 0;
  }
  const start = primes.slice(0, 8).map(p => Math.sqrt(p) % 1 * 2 ** 32 | 0);
  let s = start;
  for (let i = 0; i < 64; i++) {
    const [a, b, c, d, e, f, g, h] = s;
    const k = Math.cbrt(primes[i]) % 1 * 2 ** 32 | 0;
    const one = h + k + w[i] + (turn(e, 6) ^ turn(e, 11) ^ turn(e, 25)) + (e & f ^ ~e & g) | 0;
    const two = (turn(a, 2) ^ turn(a, 13) ^ turn(a, 22)) + (a & b ^ a & c ^ b & c);
    s = [one + two | 0, a, b, c, d + one | 0, e, f, g];
  }
  return s.map((word, i) => word + start[i] >>> 0);
}

function isOn(flag: string, user: string, settings: Record<string, Rule>): boolean | null {
  // your code here
  return null;
}
//== solution
type Rule = { percent?: number; always?: string[]; never?: string[] };

/** The number of a user from 0 to 99, ready for use. */
function bucket(flag: string, user: string): number {
  return sha256(`${flag}:${user}`).reduce((rest, word) => (rest * 2 ** 32 + word) % 100, 0);
}

/** SHA-256 for texts of up to 55 letters. In a real program the module node:crypto does this. */
function sha256(text: string): number[] {
  const primes: number[] = [];
  for (let n = 2; primes.length < 64; n++) if (primes.every(p => n % p)) primes.push(n);
  const turn = (word: number, bits: number) => word >>> bits | word << (32 - bits);
  const w: number[] = Array(64).fill(0);
  [...text, "\x80"].forEach((letter, i) => { w[i >> 2] |= letter.charCodeAt(0) << (24 - i % 4 * 8); });
  w[15] = text.length * 8;
  for (let i = 16; i < 64; i++) {
    const a = w[i - 15], b = w[i - 2];
    w[i] = w[i - 16] + w[i - 7] + (turn(a, 7) ^ turn(a, 18) ^ a >>> 3) + (turn(b, 17) ^ turn(b, 19) ^ b >>> 10) | 0;
  }
  const start = primes.slice(0, 8).map(p => Math.sqrt(p) % 1 * 2 ** 32 | 0);
  let s = start;
  for (let i = 0; i < 64; i++) {
    const [a, b, c, d, e, f, g, h] = s;
    const k = Math.cbrt(primes[i]) % 1 * 2 ** 32 | 0;
    const one = h + k + w[i] + (turn(e, 6) ^ turn(e, 11) ^ turn(e, 25)) + (e & f ^ ~e & g) | 0;
    const two = (turn(a, 2) ^ turn(a, 13) ^ turn(a, 22)) + (a & b ^ a & c ^ b & c);
    s = [one + two | 0, a, b, c, d + one | 0, e, f, g];
  }
  return s.map((word, i) => word + start[i] >>> 0);
}

function isOn(flag: string, user: string, settings: Record<string, Rule>): boolean {
  const rule = settings[flag];
  if (!rule || rule.never?.includes(user)) return false;
  if (rule.always?.includes(user)) return true;
  let percent = rule.percent ?? 0;
  if (!(percent >= 0 && percent <= 100)) percent = 0;        // also when it is no number
  return bucket(flag, user) < percent;
}
//== tests
isOn("new-checkout", "u1", { "new-checkout": { percent: 8 } })
isOn("new-checkout", "u1", { "new-checkout": { percent: 7 } })
isOn("other", "u1", { "new-checkout": { percent: 100 } })
isOn("new-checkout", "u3", { "new-checkout": { percent: 0, always: ["u3"] } })
isOn("new-checkout", "u1", { "new-checkout": { percent: 100, always: ["u1"], never: ["u1"] } })
isOn("new-checkout", "u1", { "new-checkout": { percent: 900 } })
