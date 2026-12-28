//== starter
type Event = [second: number, what: "take" | "finish", worker: string];

function ledger(events: Event[], lease: number): [string | null, number] {
  // your code here
  return ["?", 0];
}
//== solution
type Event = [second: number, what: "take" | "finish", worker: string];

function ledger(events: Event[], lease: number): [string | null, number] {
  let holder: string | null = null, done: string | null = null;
  let until = 0, number = 0;
  for (const [second, what, who] of events) {
    if (done !== null) break;
    if (what === "take" && (holder === null || second >= until)) {
      holder = who;
      until = second + lease;
      number++;
    } else if (what === "finish" && who === holder) {
      done = who;
    }
  }
  return [done, number];
}
//== tests
ledger([[0, "take", "A"], [70, "take", "B"], [90, "finish", "B"], [95, "finish", "A"]], 60)
ledger([[0, "take", "A"], [30, "take", "B"], [50, "finish", "A"]], 60)
ledger([[0, "take", "A"], [60, "take", "B"], [61, "finish", "A"]], 60)
ledger([[0, "take", "A"], [80, "finish", "A"]], 60)
