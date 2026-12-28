//@note The text speaks of the function insort of Python. Here findIndex looks for the first row with a later hour, and splice puts the new row in front of it. A Map compares objects by identity, so the partition key is a text.
// A tiny wide column table: a hash of the partition key picks the machine, the rows inside stay sorted.
type Row = [hour: number, text: string];

const MACHINES = 3;

function machineOf(key: string): number {        // a simple hash, so that every run gives the same result
  let h = 7;
  for (const letter of key) h = (h * 31 + letter.charCodeAt(0)) % 9973;
  return h % MACHINES;
}

const partitionKey = (channel: string, day: number) => `('${channel}', ${day})`;

// machine -> partition key -> sorted rows
const store = Array.from({ length: MACHINES }, () => new Map<string, Row[]>());

function insert(channel: string, day: number, hour: number, text: string): void {
  const key = partitionKey(channel, day);
  const machine = store[machineOf(key)];
  if (!machine.has(key)) machine.set(key, []);
  const rows = machine.get(key)!;
  const later = rows.findIndex((row) => row[0] > hour);       // hour is the clustering key
  rows.splice(later === -1 ? rows.length : later, 0, [hour, text]);
}

function newest(channel: string, day: number, n: number): Row[] {
  const key = partitionKey(channel, day);
  const rows = store[machineOf(key)].get(key) ?? [];
  return rows.slice(-n).reverse();                 // one machine, one partition, the last rows
}

insert("family", 1, 9, "good morning");
insert("work", 1, 10, "meeting at noon");
insert("family", 1, 12, "lunch is ready");
insert("family", 1, 11, "a late message");
insert("family", 2, 8, "new day");

console.log("newest two of family on day 1:", JSON.stringify(newest("family", 1, 2)));
let looked = 0;
for (const [i, partitions] of store.entries()) {
  const parts = [...partitions].map(([key, rows]) => `${key}: ${rows.length}`);
  for (const rows of partitions.values()) looked += rows.length;
  console.log("machine", i + 1, "holds", `{${parts.join(", ")}}`);
}

const wanted = "lunch is ready";
console.log(`who wrote '${wanted}'? no key given, so all ${looked} rows on all ${MACHINES} machines must be read`);
