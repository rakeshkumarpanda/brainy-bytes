// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "gaps" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node gaps.ts (Node.js 22.18 or newer).

type Account = { rupees: number; waiting: number };

function spend(account: Account, rupees: number): "refused" | "allowed" {
  const free = account.rupees - account.waiting;
  if (free < rupees) return "refused";
  account.rupees -= rupees;
  return "allowed";
}

function moneySeenTooEarly(): [string, number] {
  const a = { rupees: 100, waiting: 0 };
  a.rupees += 700;                         // saga 1, step 1: a refund is paid in
  const second = spend(a, 500);            // saga 2 sees the money and spends it
  a.rupees -= 700;                         // saga 1 fails later and takes the refund back
  return [second, a.rupees];
}

function oldValueWrittenBack(): number {
  const a = { rupees: 1000, waiting: 0 };
  const before = a.rupees;                 // saga 1 remembers what it found
  a.rupees -= 700;                         // saga 1, step 1
  spend(a, 100);                           // saga 2 buys something and succeeds
  a.rupees = before;                       // saga 1 undoes by writing the old value
  return a.rupees;
}

function withAMark(): [string, number] {
  const a = { rupees: 100, waiting: 0 };
  a.rupees += 700;
  a.waiting += 700;                        // the money is there, and nobody may use it yet
  const second = spend(a, 500);
  a.rupees -= 700;
  a.waiting -= 700;
  return [second, a.rupees];
}

console.log("seen too early:     saga 2 was", ...moneySeenTooEarly(), "rupees left");
console.log("old value put back:", oldValueWrittenBack(), "rupees, but 1000 - 100 = 900");
console.log("with a mark:        saga 2 was", ...withAMark(), "rupees left");
