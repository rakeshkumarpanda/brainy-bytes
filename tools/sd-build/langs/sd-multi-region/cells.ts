//@note The hash comes from the module node:crypto. It is far too large for a normal number, so it becomes a BigInt before the remainder is taken.
// A bad release and a poisonous customer, with one big system and with ten cells.
import { createHash } from "node:crypto";

//@ Five thousand customers with a name each.
const customers = Array.from({ length: 5000 }, (_, i) => `shop-${i + 1}`);

function cellOf(name: string, cells: number): number {
  //@ A hash turns the name into a large number that is always the same for this name.
  const number = BigInt("0x" + createHash("sha256").update(name).digest("hex"));
  //@ The rest of the division by the number of cells is the number of the cell.
  return Number(number % BigInt(cells));
}

const wide = (n: number, width: number): string => String(n).padStart(width);

for (const cells of [1, 10, 50]) {
  const size: number[] = Array(cells).fill(0);
  //@ We count how many customers each cell gets.
  for (const name of customers) size[cellOf(name, cells)]++;
  const hit = size[cellOf("shop-777", cells)];
  console.log(`${wide(cells, 2)} cells: smallest ${wide(Math.min(...size), 4)}, largest ${wide(Math.max(...size), 4)} customers`);
  console.log(`          shop-777 is poisonous and takes down ${wide(hit, 4)} of 5000 = ${(100 * hit / 5000).toFixed(1)}%`);
}
