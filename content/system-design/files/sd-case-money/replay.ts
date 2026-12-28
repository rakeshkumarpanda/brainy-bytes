// 8.7 Design payments, a wallet and a stock exchange
// Program "replay" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node replay.ts (Node.js 22.18 or newer).

// The same orders in the same sequence give the same exchange. In another sequence they give another one.
import { createHash } from "node:crypto";

type Order = [who: string, shares: number];
type State = { money: Record<string, number>; stock: number };

function engine(log: Order[], start = '{"money": {}, "stock": 10}'): string {
  const state: State = JSON.parse(start);                // begin empty, or from a saved snapshot
  for (const [who, shares] of log) {                     // one after the other: no clock, no dice, no threads
    const n = Math.min(shares, state.stock);
    state.stock -= n;
    state.money[who] = (state.money[who] ?? 0) - n * 100;
  }
  const money = Object.fromEntries(Object.entries(state.money).sort());   // the names always in the same order
  return JSON.stringify({ money, stock: state.stock }).replaceAll(":", ": ").replaceAll(",", ", ");
}

const mark = (state: string) => createHash("sha256").update(state).digest("hex").slice(0, 8);

const log: Order[] = [["Asha", 6], ["Bela", 6], ["Chen", 2]];   // the sequencer has given them the numbers 1, 2 and 3
const first = engine(log), second = engine(log);
console.log("first copy ", mark(first), first);
console.log("second copy", mark(second), second);
const other = engine([log[1], log[0], log[2]]);
console.log("other order", mark(other), other);

const snapshot = engine(log.slice(0, 2));                // saved after order 2, then the machine died
const again = engine(log.slice(2), snapshot);            // a new machine loads it and replays the rest
console.log("after the crash", mark(again), "the same as before:", again === first);
