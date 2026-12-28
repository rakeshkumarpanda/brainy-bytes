//@note The two writers are two async functions that run at the same time. Both wait for the same promise after they have looked, so both have seen the same version.
// A table made of files. A commit swaps one small pointer, and readers never see half of a change.
import { randomUUID } from "node:crypto";
import { existsSync } from "node:fs";
import { link, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";

type DataFile = { file: string; rows: number; min: number; max: number };

const home = await mkdtemp(join(tmpdir(), "lake-"));
const path = (name: string) => join(home, name);

class Conflict extends Error {}

async function write(name: string, data: unknown): Promise<string> {
  await writeFile(path(name), JSON.stringify(data));
  return name;
}

async function load<T>(name: string): Promise<T> {
  return JSON.parse(await readFile(path(name), "utf8"));
}

/** The highest version that exists. Real tables ask a catalog for this. */
function newest(): number {
  let n = 0;
  while (existsSync(path(`v${n + 1}.json`))) n += 1;
  return n;
}

async function snapshot(version = newest()): Promise<[version: number, files: DataFile[]]> {
  return [version, version > 0 ? await load<DataFile[]>(`v${version}.json`) : []];
}

/** Make version basedOn + 1, if nobody else has made it. */
async function commit(basedOn: number, files: DataFile[]): Promise<void> {
  const draft = await write(`draft-${randomUUID()}`, files);
  try {
    //@ One step that either works or fails. Two writers cannot both make version 4.
    await link(path(draft), path(`v${basedOn + 1}.json`));              // fails if the name is taken
  } catch (error) {
    //@ Somebody else was quicker.
    if ((error as NodeJS.ErrnoException).code === "EEXIST") throw new Conflict();
    throw error;
  }
}

/** Add rows. Another writer may be quicker, then look again and try again. */
async function add(name: string, rows: number[], bothHaveLooked?: () => Promise<void>): Promise<number> {
  //@ For each data file the list keeps the smallest and the largest value.
  const data = { file: await write(name, rows), rows: rows.length, min: Math.min(...rows), max: Math.max(...rows) };
  for (let tries = 1; ; tries++) {
    const [version, files] = await snapshot();
    if (tries === 1) await bothHaveLooked?.();                          // both have seen the same version
    try {
      await commit(version, [...files, data]);
      return tries;
    } catch (error) {
      //@ Only the small list must be written again, not the data.
      if (!(error instanceof Conflict)) throw error;                    // the data file can stay, only the list is new
    }
  }
}

async function read({ version, atLeast = -Infinity }: { version?: number; atLeast?: number } = {}): Promise<{ rows: number[]; said: string }> {
  const [, files] = await snapshot(version);
  //@ Files that cannot contain a match are not even opened.
  const chosen = files.filter(f => f.max >= atLeast);
  const parts = await Promise.all(chosen.map(f => load<number[]>(f.file)));
  const rows = parts.flat().filter(row => row >= atLeast).sort((a, b) => a - b);
  return { rows, said: `[${rows.join(", ")}] ${chosen.length} of ${files.length} files opened` };
}

await add("a.data", [3, 8, 12]);
await add("b.data", [20, 25, 31]);
//@ The file is there, and no list names it.
await write("c.data", [99, 98]);                                        // a writer that died before its commit
console.log("version", newest(), (await read()).said);

const gate = Promise.withResolvers<void>();
let looked = 0;
//@ Both writers read version 2 before either commits.
const bothHaveLooked = () => {
  if (++looked === 2) gate.resolve();
  return gate.promise;
};
const tries = await Promise.all([40, 50].map(n => add(`${n}.data`, [n], bothHaveLooked)));
console.log("two writers at once, tries:", tries.sort(), " version", newest());
console.log("now:       ", (await read()).said);
//@ Old lists still exist, so the past can be read.
console.log("version 2: ", (await read({ version: 2 })).said);
console.log("above 30:  ", (await read({ atLeast: 30 })).said);
const [version] = await snapshot();
await write("big.data", (await read()).rows);
//@ Compaction is only another commit.
await commit(version, [{ file: "big.data", rows: 8, min: 3, max: 50 }]);    // many small files become one
console.log("compacted: ", (await read()).said, " version", newest());
await rm(home, { recursive: true });
