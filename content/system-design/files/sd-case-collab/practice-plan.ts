// 8.4 Collaborative editing and offline sync
// Assignment: What to do with each file. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-plan.ts (Node.js 22.18 or newer).

type Files = Record<string, number>;                 // file name -> version

function plan(agreed: Files, laptop: Files, server: Files): Record<string, string> {
  // your code here. laptop["x"] is undefined if there is no file x
  return {};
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
  await bbCheck("plan({ a: 1 }, { a: 1 }, { a: 2 })", "{\"a\":\"download\"}", () => plan({ a: 1 }, { a: 1 }, { a: 2 }));
  await bbCheck("plan({ a: 1, b: 1 }, { a: 1 }, { b: 1 })", "{\"a\":\"delete here\",\"b\":\"delete there\"}", () => plan({ a: 1, b: 1 }, { a: 1 }, { b: 1 }));
  await bbCheck("plan({}, { n: 1 }, { m: 1 })", "{\"n\":\"upload\",\"m\":\"download\"}", () => plan({}, { n: 1 }, { m: 1 }));
  await bbCheck("plan({ p: 1 }, { p: 2 }, { p: 3 })", "{\"p\":\"keep both\"}", () => plan({ p: 1 }, { p: 2 }, { p: 3 }));
  await bbCheck("plan({ p: 1, q: 1 }, { p: 2 }, { q: 2 })", "{\"p\":\"upload\",\"q\":\"download\"}", () => plan({ p: 1, q: 1 }, { p: 2 }, { q: 2 }));
  await bbCheck("plan({ s: 1 }, { s: 5 }, { s: 5 })", "{}", () => plan({ s: 1 }, { s: 5 }, { s: 5 }));
}
bbMain();
