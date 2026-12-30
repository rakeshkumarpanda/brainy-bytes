// 3.1 Database basics for design
// Program "levels" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node levels.ts (Node.js 22.18 or newer).

// How many pages must be read to find one row? A scan reads the whole table, an index one page per level.
const rowsPerPage = 110;          // rows of our customer table that fit into one page of 8 KB
const fanOut = 200;               // entries that fit into one page of the index

const column = (n: number, width: number) => n.toLocaleString("en-US").padStart(width);

console.log("        rows   pages in a scan   index levels   pages with the index");
for (const rows of [1_000, 1_000_000, 1_000_000_000]) {
  const scan = Math.ceil(rows / rowsPerPage);
  let levels = 1, reach = fanOut;
  while (reach < rows) {                    // every level multiplies the reach by the fan out
    reach *= fanOut;
    levels++;
  }
  console.log(column(rows, 12), column(scan, 17), column(levels, 14), column(levels + 1, 22));
}
