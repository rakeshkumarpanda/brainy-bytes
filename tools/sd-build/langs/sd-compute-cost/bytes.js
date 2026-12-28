//@note The function gzipSync comes from the module node:zlib.
//@varies JSON.stringify writes no spaces after commas and colons. The plain answer is therefore about a tenth smaller than the one in the text, and the two sums for it are 20 and 34 dollars in place of 22 and 38.
// What one answer costs on its way, before and after packing it.
import { gzipSync } from "node:zlib";

const orders = Array.from({ length: 60 }, (_, i) => ({ order_id: 100000 + i, status: "delivered", city: "Pune", total_cents: 1999 + i * 7 }));
const plain = Buffer.from(JSON.stringify(orders));
const small = Buffer.from(JSON.stringify(orders, ["order_id", "status"]));       // what the list on the phone really shows

const perMonth = 50_000_000;                          // answers per month
const out = 0.09, nat = 0.045, zones = 0.02;          // dollars per GB, AWS N. Virginia, 25 December 2026
const sizes = {
  "everything, plain": plain.length,
  "everything, gzip": gzipSync(plain).length,
  "two fields, gzip": gzipSync(small).length,
};
for (const [name, size] of Object.entries(sizes)) {
  const gb = size * perMonth / 1e9;
  console.log(`${name}: about ${(size / 1000).toFixed(1)} KB, ${gb.toFixed(0)} GB per month, to the internet ${(gb * out).toFixed(0)} dollars`);
}
const gb = plain.length * perMonth / 1e9;
console.log(`the plain one through a NAT gateway and between two zones as well: ${(gb * (out + nat + zones)).toFixed(0)} dollars`);
