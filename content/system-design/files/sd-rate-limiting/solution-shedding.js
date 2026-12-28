// 2.6 Rate limiting and load shedding
// Assignment: Refuse the least important first. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-shedding.js (Node.js 22 or newer).

      // level is the class of the task

function shed(requests, capacity) {
  const order = [...requests.keys()].sort((a, b) => requests[a][0] - requests[b][0]);
  const taken = [];
  for (const i of order) {
    const cost = requests[i][1];
    if (cost <= capacity) {
      capacity -= cost;
      taken.push(i);
    }
  }
  return taken.sort((a, b) => a - b);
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
  await bbCheck("shed([[1, 1], [0, 1], [2, 1], [0, 1]], 3)", "[0,1,3]", () => shed([[1, 1], [0, 1], [2, 1], [0, 1]], 3));
  await bbCheck("shed([[2, 5], [1, 5], [0, 5]], 10)", "[1,2]", () => shed([[2, 5], [1, 5], [0, 5]], 10));
  await bbCheck("shed([[0, 8], [0, 5], [1, 2]], 10)", "[0,2]", () => shed([[0, 8], [0, 5], [1, 2]], 10));
  await bbCheck("shed([[0, 1]], 0)", "[]", () => shed([[0, 1]], 0));
  await bbCheck("shed([], 5)", "[]", () => shed([], 5));
}
bbMain();
