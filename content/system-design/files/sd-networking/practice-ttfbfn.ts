// 1.2 Networking that changes designs
// Assignment: Time to first byte. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-ttfbfn.ts (Node.js 22.18 or newer).

function ttfb(stack: string, rtt: number, serverMs: number): number {
  // your code here
  return 0;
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
  await bbCheck("ttfb(\"tls12\", 100, 20)", "420", () => ttfb("tls12", 100, 20));
  await bbCheck("ttfb(\"tls13\", 80, 20)", "260", () => ttfb("tls13", 80, 20));
  await bbCheck("ttfb(\"quic\", 50, 0)", "100", () => ttfb("quic", 50, 0));
  await bbCheck("ttfb(\"0rtt\", 80, 20)", "100", () => ttfb("0rtt", 80, 20));
}
bbMain();
