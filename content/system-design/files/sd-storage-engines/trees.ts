// 3.3 Logs, LSM trees and B-trees
// Program "trees" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node trees.ts (Node.js 22.18 or newer).

// How many levels does a tree of pages need, and what do the two kinds of engine write?
const PAGE = 8192;

function levels(rows: number, entry: number, full = 0.7): [perPage: number, depth: number] {
  const perPage = Math.floor(PAGE * full / entry);   // entries that fit into one page
  let pages = rows, depth = 0;
  while (pages > 1) {
    pages = Math.ceil(pages / perPage);
    depth++;
  }
  return [perPage, depth];
}

for (const rows of [1_000_000, 1_000_000_000]) {
  for (const entry of [20, 100]) {
    const [fan, depth] = levels(rows, entry);
    const count = rows.toLocaleString("en-US").padStart(13);
    console.log(`${count} rows, ${String(entry).padStart(3)} bytes per entry: ${String(fan).padStart(3)} per page, ${depth} levels`);
  }
}

console.log();
const row = 100;                                      // a small row of 100 bytes is changed
const btree = 2 * PAGE + 2 * row;                     // worst case: the page in full in the log, and once in its place
console.log(`B-tree, one lonely change in a page: ${(btree / row).toFixed(0)} bytes written for each byte`);
console.log(`B-tree, 40 changes in the same page: ${((2 * PAGE + 40 * row) / (40 * row)).toFixed(0)} bytes`);
const lsm = [1, 1, 2, 10, 10, 10];                    // log, first file, small merge, then three levels of tenfold size
console.log(`LSM tree with levels up to 512 GB:   ${lsm.reduce((sum, part) => sum + part)} bytes`);
