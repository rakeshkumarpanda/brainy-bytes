// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: What does the returning client get?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-resume.js (Node.js 22 or newer).

function resume(memory, newest, last) {
  // your code here
  return ["?"];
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
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 3)", "[\"d\",\"e\"]", () => resume([[4, "d"], [5, "e"]], 5, 3));
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 5)", "[]", () => resume([[4, "d"], [5, "e"]], 5, 5));
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 2)", "\"load\"", () => resume([[4, "d"], [5, "e"]], 5, 2));
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 9)", "\"load\"", () => resume([[4, "d"], [5, "e"]], 5, 9));
  await bbCheck("resume([], 5, 5)", "[]", () => resume([], 5, 5));
  await bbCheck("resume([], 5, 4)", "\"load\"", () => resume([], 5, 4));
  await bbCheck("resume([[4, \"d\"], [5, \"e\"]], 5, 4)", "[\"e\"]", () => resume([[4, "d"], [5, "e"]], 5, 4));
}
bbMain();
