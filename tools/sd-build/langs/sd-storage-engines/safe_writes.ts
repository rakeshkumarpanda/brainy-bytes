//@note The program uses the calls that end with Sync. They wait for the answer of the operating system, so the times are the times of the disk. A server would take fsync from node:fs/promises, because a Sync call stops all other work of the program.
//@varies The times depend on the disk and on the language, so they differ from run to run. The order and the large gaps stay the same.
// What does a safe write cost? 200 small records: one fsync for each of them, then one fsync for groups of 20.
import { closeSync, fsyncSync, mkdtempSync, openSync, writeSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const path = join(mkdtempSync(join(tmpdir(), "safe-")), "log");
const record = Buffer.from("transaction 4711 committed".padEnd(100));

// Returns the time for all records in microseconds. A group of 0 means: never wait for the disk.
function writeLog(records: number, group: number): number {
  const file = openSync(path, "w");
  const start = performance.now();
  for (let i = 1; i <= records; i++) {
    //@ Node does not hold anything back here, each write goes to the operating system.
    writeSync(file, record);                         // the operating system has it, the disk perhaps not
    //@ Wait until the disk says that it has the data.
    if (group > 0 && i % group === 0) fsyncSync(file);
  }
  const time = (performance.now() - start) * 1000;
  closeSync(file);
  return time;
}

writeLog(20_000, 0);                                 // warm up
writeLog(50, 1);
//@ One wait for each record, one wait for twenty records, and no wait at all.
const one = writeLog(200, 1), grouped = writeLog(200, 20), unsafe = writeLog(200, 0);
const show = (time: number) => (time / 200).toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).padStart(8);
console.log(`one fsync for each record:   ${show(one)} microseconds for each record`);
console.log(`one fsync for 20 records:    ${show(grouped)} microseconds for each record`);
console.log(`no fsync, not safe:          ${show(unsafe)} microseconds for each record`);
