// 3.3 Logs, LSM trees and B-trees
// Program "walcrash" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node walcrash.ts (Node.js 22.18 or newer).

// Two transfers between accounts, and a power failure at every possible moment.
type Page = "a" | "b";
type Pages = Record<Page, number>;
type Line = { tx: number; page: Page; value: number } | { tx: number; commit: true };

const pages: Page[] = ["a", "b"];
const transfers: [number, Pages][] = [[1, { a: 4, b: 4 }], [2, { a: 1, b: 7 }]];
const want = ["[5,3]", "[4,4]", "[1,7]"];         // the accounts after 0, 1 and 2 transfers

function run(crashAfter: number, useLog: boolean): { ok: boolean; now: number[] } {
  const memory: Pages = { a: 5, b: 3 };
  const disk = { ...memory };                     // the pages in their places
  const log: Line[] = [];                         // log on disk
  const answered: number[] = [];                  // what the customer was told

  function* steps(): Generator<void> {
    for (const [tx, change] of transfers) {
      for (const page of pages) {
        log.push({ tx, page, value: change[page] }); yield;
        memory[page] = change[page]; yield;
      }
      if (!useLog) {                              // without a log the pages must go out before we answer
        for (const page of pages) { disk[page] = memory[page]; yield; }
      }
      log.push({ tx, commit: true }); yield;
      answered.push(tx); yield;
    }
    for (const page of pages) {                   // with a log the pages may go out much later
      disk[page] = memory[page]; yield;
    }
  }

  let n = 0;
  for (const _ of steps()) {
    n += 1;
    if (n === crashAfter) break;                  // the power fails, memory is lost
  }
  if (useLog) {
    const done = new Set(log.filter((line) => "commit" in line).map((line) => line.tx));
    for (const line of log) {                     // recovery: repeat what was committed
      if ("page" in line && done.has(line.tx)) disk[line.page] = line.value;
    }
  }
  const now = [disk.a, disk.b];
  // no transfer is half done, and nothing is lost that was confirmed
  return { ok: want.indexOf(JSON.stringify(now)) >= answered.length, now };
}

for (const useLog of [false, true]) {
  const bad: [number, number[]][] = [];
  for (let n = 1; n <= 16; n++) {
    const { ok, now } = run(n, useLog);
    if (!ok) bad.push([n, now]);
  }
  console.log(useLog ? "with log:" : "no log:  ", bad.length, "of 16 moments are bad", JSON.stringify(bad));
}
