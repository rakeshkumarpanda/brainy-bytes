// 8.9 Design a web crawler and a job scheduler
// Assignment: Which result counts. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-ledger.js (Node.js 22 or newer).

function ledger(events, lease) {
  let holder = null, done = null;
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

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("ledger([[0, \"take\", \"A\"], [70, \"take\", \"B\"], [90, \"finish\", \"B\"], [95, \"finish\", \"A\"]], 60)", "[\"B\",2]", () => ledger([[0, "take", "A"], [70, "take", "B"], [90, "finish", "B"], [95, "finish", "A"]], 60));
  await bbCheck("ledger([[0, \"take\", \"A\"], [30, \"take\", \"B\"], [50, \"finish\", \"A\"]], 60)", "[\"A\",1]", () => ledger([[0, "take", "A"], [30, "take", "B"], [50, "finish", "A"]], 60));
  await bbCheck("ledger([[0, \"take\", \"A\"], [60, \"take\", \"B\"], [61, \"finish\", \"A\"]], 60)", "[null,2]", () => ledger([[0, "take", "A"], [60, "take", "B"], [61, "finish", "A"]], 60));
  await bbCheck("ledger([[0, \"take\", \"A\"], [80, \"finish\", \"A\"]], 60)", "[\"A\",1]", () => ledger([[0, "take", "A"], [80, "finish", "A"]], 60));
}
bbMain();
