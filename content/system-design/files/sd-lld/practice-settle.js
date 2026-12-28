// 8.14 The low level design round
// Assignment: Settle the debts of a group. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-settle.js (Node.js 22 or newer).

function settle(expenses) {
  // your code here
  return [["", "", 0]];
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
  await bbCheck("settle([[\"Ana\", 9000, [\"Ana\", \"Ben\", \"Cem\"]]])", "[[\"Ben\",\"Ana\",3000],[\"Cem\",\"Ana\",3000]]", () => settle([["Ana", 9000, ["Ana", "Ben", "Cem"]]]));
  await bbCheck("settle([[\"Ana\", 1000, [\"Ana\", \"Ben\", \"Cem\"]], [\"Ben\", 100, [\"Cem\"]]])", "[[\"Cem\",\"Ana\",433],[\"Ben\",\"Ana\",233]]", () => settle([["Ana", 1000, ["Ana", "Ben", "Cem"]], ["Ben", 100, ["Cem"]]]));
  await bbCheck("settle([[\"Ana\", 500, [\"Ben\"]], [\"Ben\", 500, [\"Ana\"]]])", "[]", () => settle([["Ana", 500, ["Ben"]], ["Ben", 500, ["Ana"]]]));
  await bbCheck("settle([[\"Ana\", 500, [\"Ben\"]], [\"Ben\", 500, [\"Cem\"]]])", "[[\"Cem\",\"Ana\",500]]", () => settle([["Ana", 500, ["Ben"]], ["Ben", 500, ["Cem"]]]));
}
bbMain();
