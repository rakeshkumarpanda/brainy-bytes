//@note A Buffer has a method for every kind of number, for example writeInt32LE. They do the work of struct.pack in Python. The generator of JavaScript takes no seed, so the program brings a small one that always gives the same numbers.
//@varies The random numbers are others than those of Python, so the sizes after the compression differ a little. The order of the columns is the same.
// 200,000 orders in two files: row after row, and column after column. One report needs only two of the columns.
import { mkdtempSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { deflateSync } from "node:zlib";

let seed = 7;
function random(): number {                                // mulberry32, a number from 0 up to 1
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
}

function randomCountry(): string {                         // India has 60 percent of the orders, Germany 15 and so on
  const x = random() * 100;
  return x < 60 ? "IN" : x < 75 ? "DE" : x < 90 ? "US" : x < 97 ? "BR" : "JP";
}

const N = 200_000;
const rows = Buffer.alloc(50 * N);
const columns = {
  number: Buffer.alloc(8 * N), day: Buffer.alloc(4 * N), country: Buffer.alloc(2 * N),
  amount: Buffer.alloc(4 * N), comment: Buffer.alloc(32 * N),
};
for (let i = 0; i < N; i++) {
  columns.number.writeBigInt64LE(BigInt(1_000_000 + i), 8 * i);            // order number, 8 bytes
  columns.day.writeInt32LE(20_000 + Math.floor(i / 2_000), 4 * i);         // day, 4 bytes, the orders arrive in order of time
  columns.country.write(randomCountry(), 2 * i);                           // 2 bytes
  columns.amount.writeInt32LE(100 + Math.floor(random() * 4_901), 4 * i);  // amount, 4 bytes
  //@ A comment of noise. It stands for text that cannot be compressed.
  for (let k = 0; k < 32; k++) columns.comment[32 * i + k] = random() * 256;
  let at = 50 * i;
  for (const column of Object.values(columns)) {
    const width = column.length / N;
    //@ One order as 50 bytes, all five values side by side.
    at += column.copy(rows, at, width * i, width * (i + 1));
  }
}

const folder = mkdtempSync(join(tmpdir(), "orders-"));
writeFileSync(join(folder, "rows"), rows);
//@ One file for each column.
for (const [name, column] of Object.entries(columns)) writeFileSync(join(folder, name), column);

const show = (n: number) => n.toLocaleString("en-US");
const size = (name: string) => statSync(join(folder, name)).size;
const total = Object.keys(columns).reduce((sum, name) => sum + size(name), 0);
console.log(`row file ${show(size("rows"))} bytes, column files ${show(total)} bytes`);

//@ The whole file must be read to get two of the five values.
const data = readFileSync(join(folder, "rows"));           // question: total amount for India
let fromRows = 0;
for (let at = 0; at < data.length; at += 50) {
  if (data.toString("latin1", at + 12, at + 14) === "IN") fromRows += data.readInt32LE(at + 14);
}
//@ Two small files are enough. The position in the file connects them: entry 17 of both belongs to order 17.
const country = readFileSync(join(folder, "country")), amount = readFileSync(join(folder, "amount"));
let fromColumns = 0;
for (let i = 0; i < N; i++) {
  if (country.toString("latin1", 2 * i, 2 * i + 2) === "IN") fromColumns += amount.readInt32LE(4 * i);
}
console.log("same answer:", fromRows === fromColumns);
console.log(`bytes read: rows ${show(data.length)}, columns ${show(country.length + amount.length)}`);

console.log("compressed with zlib");
//@ The same general compression for both, to be fair.
const compressed = (raw: Buffer) => (100 * deflateSync(raw).length / raw.length).toFixed(1).padStart(5);
console.log(`  row file   ${compressed(data)}% of its size`);
for (const name of Object.keys(columns)) {
  console.log(`  ${name.padEnd(9)}  ${compressed(readFileSync(join(folder, name)))}% of its size`);
}
