// 8.5 Design nearby search and ride hailing
// Assignment: A trip that refuses nonsense. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-trip.ts (Node.js 22.18 or newer).

const steps: Record<string, Record<string, string>> = {
  asked: { offer: "offered", cancel: "cancelled" },
  offered: { accept: "accepted", decline: "asked", timeout: "asked", cancel: "cancelled" },
  accepted: { arrive: "waiting", cancel: "cancelled" },
  waiting: { start: "driving", cancel: "cancelled" },
  driving: { finish: "finished" },
};

function trip(messages: string[]): [state: string, refused: number] {
  let state = "asked", refused = 0;
  for (const message of messages) {
    const next = steps[state]?.[message];
    if (next === undefined) refused += 1;
    else state = next;
  }
  return [state, refused];
}

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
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
