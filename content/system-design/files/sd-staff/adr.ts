// 8.15 Staff level design
// Program "adr" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node adr.ts (Node.js 22.18 or newer).

// Small check for a folder of decision records, to run on every change. The records are shortened to what the check needs.
type Decision = { no: number; title: string; status: "accepted" | "superseded"; replaces?: number; badNews: boolean };

const records: Decision[] = [
  { no: 1, title: "Use PostgreSQL for orders", status: "accepted", badNews: true },
  { no: 2, title: "Send mails from the web server", status: "superseded", badNews: true },
  { no: 3, title: "Send mails through a queue", status: "accepted", replaces: 2, badNews: true },
  { no: 4, title: "Keep sessions in Redis", status: "accepted", badNews: false },
  { no: 6, title: "One repository for all services", status: "accepted", replaces: 1, badNews: true },
];

function problems(records: Decision[]): string[] {
  const byNo = new Map(records.map(r => [r.no, r]));
  const found: string[] = [];
  for (let want = 1; want <= records.length; want++) {
    if (!byNo.has(want)) found.push(`${want}: the number is missing. Was a record deleted?`);
  }
  for (const r of records) {
    if (!r.badNews) found.push(`${r.no}: only good consequences are listed`);
    const old = r.replaces ? byNo.get(r.replaces) : undefined;
    if (old && old.status !== "superseded") found.push(`${r.no} replaces ${old.no}, but ${old.no} still says ${old.status}`);
  }
  return found;
}

for (const line of problems(records)) console.log(line);
const valid = records.filter(r => r.status === "accepted").map(r => r.title);
console.log(valid.length, "decisions claim to be valid today");
