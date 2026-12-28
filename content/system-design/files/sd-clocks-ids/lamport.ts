// 4.2 Time, order and unique ids
// Program "lamport" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node lamport.ts (Node.js 22.18 or newer).

// Lamport clocks. Nobody looks at the wall. Everybody only counts.
type Name = "Asha" | "Bilal" | "Chen";
const story: [who: Name, what: string, letter?: string][] = [
  ["Asha", "writes the list"],
  ["Chen", "makes tea"],
  ["Asha", "sends the list", "list"],
  ["Bilal", "gets the list", "list"],
  ["Bilal", "goes shopping"],
  ["Chen", "washes the cups"],
  ["Bilal", "sends the bill", "bill"],
  ["Chen", "gets the bill", "bill"],
];
const clock: Record<Name, number> = { Asha: 0, Bilal: 0, Chen: 0 };
const onTheWay = new Map<string, number>();
const seen: { number: number; who: Name; what: string }[] = [];
for (const [who, what, letter = ""] of story) {
  // receive: jump past the number on the letter
  clock[who] = Math.max(clock[who], onTheWay.get(letter) ?? 0);
  clock[who] += 1;                                          // every event counts one up
  if (what.startsWith("sends")) onTheWay.set(letter, clock[who]);  // the letter carries the number
  seen.push({ number: clock[who], who, what });
}

for (const { number, who, what } of seen) console.log(`${who.padEnd(6)} ${number}  ${what}`);
console.log();
console.log("one order for everybody, ties broken by name:");
const order = seen.toSorted((a, b) => a.number - b.number || (a.who < b.who ? -1 : 1));
console.log(order.map(e => `${e.number}${e.who[0]}`).join(" / "));
