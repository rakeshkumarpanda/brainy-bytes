//@note The hash comes from node:crypto. The numbers go up to 2 to the power of 42, and the bit operators of TypeScript cut everything to 32 bits, so the program cuts the number with a division and uses the operator for XOR only on the halves of 21 bits.
// From a counter to codes that show no order: write the number in base 62, after shuffling it with a secret.
import { createHash } from "node:crypto";

const LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
const SPACE = 62 ** 7;                                // all codes with seven characters
const HALF = 2 ** 21;
const SECRET = "keep me in the vault";

function base62(number: number, length = 7): string {
  let out = "";
  for (let i = 0; i < length; i++) {
    out = LETTERS[number % 62] + out;
    number = Math.floor(number / 62);
  }
  return out;
}

function mix(step: number, half: number, secret: string): number {
  return createHash("sha256").update(`${secret}/${step}/${half}`).digest().readUInt32BE(0) % HALF;
}

/** A Feistel network: every number below 2**42 gets a different number below 2**42. */
function shuffle(number: number, secret: string, rounds = [0, 1, 2, 3]): number {
  let left = Math.floor(number / HALF), right = number % HALF;
  for (const step of rounds) [left, right] = [right, left ^ mix(step, right, secret)];
  return right * HALF + left;                         // the halves change places once more
}

function code(number: number, secret = SECRET): number {
  number = shuffle(number, secret);
  while (number >= SPACE) number = shuffle(number, secret);      // 2**42 is a little larger than 62**7
  return number;
}

console.log("125 in base 62:", base62(125, 2), "because 125 = 2 x 62 + 1");
console.log("number        plain     shuffled");
for (const n of [1_000_001, 1_000_002, 1_000_003]) {
  console.log(`${String(n).padStart(9)}   ${base62(n)}      ${base62(code(n))}`);
}
let back = shuffle(code(1_000_003), SECRET, [3, 2, 1, 0]);       // the rounds in the other order
while (back >= SPACE) back = shuffle(back, SECRET, [3, 2, 1, 0]);
console.log("with the secret we get back:", back);
