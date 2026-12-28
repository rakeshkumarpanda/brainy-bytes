// 8.5 Design nearby search and ride hailing
// Assignment: A trip that refuses nonsense. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-trip.js (Node.js 22 or newer).

function trip(messages) {
  let state = "asked", refused = 0;
  // your code here
  return [state, refused];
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
  await bbCheck("trip([\"offer\", \"accept\", \"arrive\", \"start\", \"finish\"])", "[\"finished\",0]", () => trip(["offer", "accept", "arrive", "start", "finish"]));
  await bbCheck("trip([\"offer\", \"cancel\", \"accept\"])", "[\"cancelled\",1]", () => trip(["offer", "cancel", "accept"]));
  await bbCheck("trip([\"offer\", \"timeout\", \"accept\", \"offer\", \"accept\", \"accept\"])", "[\"accepted\",2]", () => trip(["offer", "timeout", "accept", "offer", "accept", "accept"]));
  await bbCheck("trip([\"offer\", \"accept\", \"arrive\", \"start\", \"cancel\"])", "[\"driving\",1]", () => trip(["offer", "accept", "arrive", "start", "cancel"]));
}
bbMain();
