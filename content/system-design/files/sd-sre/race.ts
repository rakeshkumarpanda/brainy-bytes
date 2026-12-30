// 7.2 SLOs, incidents and postmortems
// Program "race" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node race.ts (Node.js 22.18 or newer).

// Two workers bring address plans to DNS, and one of them is slow. A model of the fault, not the real program.
function run(checkWhenWriting: boolean): void {
  const plans = new Map([1, 2, 3, 4].map(n => [n, [`10.0.${n}.1`, `10.0.${n}.2`]]));    // plan 4 is the newest
  let active = 1;                                                    // plan 1 is in use

  // The slow worker takes plan 2. It checks once that this is newer than the active one, and is held up.
  const slow = 2;
  let allowed = slow > active;
  console.log("slow worker : plan 2 is newer than plan", active, "->", allowed);

  active = 4;                                                        // the quick worker brings the newest plan
  console.log("quick worker: plan 4 is active");

  // The slow worker goes on. Its permission is old by now.
  if (checkWhenWriting) allowed = slow > active;                     // look again in the same step as the write
  if (allowed) active = slow;
  console.log(allowed ? "slow worker : writes plan 2" : "slow worker : plan 2 is refused", "-> active plan", active);

  for (const n of [...plans.keys()].filter(n => n < 4 - 1)) {        // the quick worker tidies up old plans
    if (checkWhenWriting && n === active) continue;
    plans.delete(n);
  }
  console.log("clean up    : plans left", JSON.stringify([...plans.keys()]));
  console.log("DNS answers :", JSON.stringify(plans.get(active)) ?? "nothing, the record is empty");
}

console.log("checked only at the start");
run(false);
console.log("checked in the moment of writing");
run(true);
