// 7.3 Changing code and settings safely
// Program "config" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node config.ts (Node.js 22.18 or newer).

// One settings file, four ways to receive it. The program has room for 200 rules, as in a real case of 2025.
const ROOM = 200;

/** The code that really uses the file. It gives up when the rules do not fit. */
function parse(text: string): string[] {
  const rules = text.split(" ").filter(line => line);
  if (rules.length === 0) throw new Error("no rules at all");
  if (rules.length > ROOM) throw new Error(`${rules.length} rules, room for ${ROOM}`);
  return rules;
}

/** A second description of the same file, written by another team. */
function otherCheck(text: string): boolean {
  return text.split(" ").length <= 1000;
}

class Server {
  readonly keepLast: boolean;
  rules = ["r1"];
  alive = true;
  alarm = "";

  constructor(keepLast: boolean) {
    this.keepLast = keepLast;
  }

  receive(text: string): void {
    try {
      this.rules = parse(text);
    } catch (e) {
      this.alarm = (e as Error).message;
      this.alive = this.keepLast;                       // without a last good copy the program dies
    }
  }
}

type Gate = (text: string) => boolean;

function publish(text: string, fleet: Server[], gate: Gate | null, steps: number[]): string {
  if (gate && !gate(text)) return "refused at the gate";
  let done = 0;
  for (const size of steps) {
    for (const server of fleet.slice(done, size)) server.receive(text);
    done = size;
    if (fleet.slice(0, done).some(s => s.alarm)) return `stopped after ${done}`;
  }
  return "sent to all";
}

function realCheck(text: string): boolean {              // the gate runs the very code that will read the file
  try {
    return parse(text).length > 0;
  } catch {
    return false;
  }
}

const good = Array.from({ length: 120 }, (_, i) => `r${i}`).join(" ");
const double = good + " " + good;                        // each rule twice, because a query changed
const ways: [name: string, keep: boolean, gate: Gate | null, steps: number[]][] = [
  ["no protection       ", false, null, [100]],
  ["other team's check  ", false, otherCheck, [100]],
  ["keep the last good  ", true, null, [100]],
  ["steps of 1, 10, 100 ", true, null, [1, 10, 100]],
  ["check with real code", true, realCheck, [1, 10, 100]],
];
for (const [name, keep, gate, steps] of ways) {
  const fleet = Array.from({ length: 100 }, () => new Server(keep));
  publish(good, fleet, gate, steps);
  const what = publish(double, fleet, gate, steps);
  const alive = fleet.filter(s => s.alive).length, alarms = fleet.filter(s => s.alarm).length;
  console.log(`${name}: ${what.padEnd(20)} alive ${String(alive).padStart(3)}, saw the bad file ${String(alarms).padStart(3)}`);
}
