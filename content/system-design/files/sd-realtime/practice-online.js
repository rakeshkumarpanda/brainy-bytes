// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: Who has a green dot?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-online.js (Node.js 22 or newer).

function online(signs, now, patience) {
  // your code here
  return [["?", 0]];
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
  await bbCheck("online([[0, \"asha\", \"phone\"], [5, \"asha\", \"laptop\"], [5, \"ben\", \"phone\"]], 10, 25)", "[[\"asha\",2],[\"ben\",1]]", () => online([[0, "asha", "phone"], [5, "asha", "laptop"], [5, "ben", "phone"]], 10, 25));
  await bbCheck("online([[0, \"asha\", \"phone\"], [20, \"asha\", \"laptop\"], [5, \"ben\", \"phone\"]], 30, 25)", "[[\"asha\",1]]", () => online([[0, "asha", "phone"], [20, "asha", "laptop"], [5, "ben", "phone"]], 30, 25));
  await bbCheck("online([[20, \"ben\", \"phone\"], [0, \"ben\", \"phone\"]], 30, 25)", "[[\"ben\",1]]", () => online([[20, "ben", "phone"], [0, "ben", "phone"]], 30, 25));
  await bbCheck("online([[50, \"ben\", \"phone\"]], 30, 25)", "[]", () => online([[50, "ben", "phone"]], 30, 25));
  await bbCheck("online([], 30, 25)", "[]", () => online([], 30, 25));
}
bbMain();
