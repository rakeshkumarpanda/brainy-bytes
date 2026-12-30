// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: Is there a path?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-graph.ts (Node.js 22.18 or newer).

function may(facts: [who: string, what: string][], person: string, thing: string): string[] | null {
  const sorted = [...facts].sort((a, b) => (a[1] < b[1] ? -1 : 1));
  let chains = [[person]];                                // in alphabetical order on every level
  const seen = new Set([person]);
  while (chains.length > 0) {
    const longer: string[][] = [];
    for (const chain of chains) {
      for (const [who, what] of sorted) {
        if (who !== chain[chain.length - 1] || seen.has(what)) continue;
        if (what === thing) return [...chain, what];
        seen.add(what);
        longer.push([...chain, what]);
      }
    }
    chains = longer;
  }
  return null;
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
  await bbCheck("may([[\"carl\", \"leads\"], [\"leads\", \"team\"], [\"team\", \"tea\"], [\"tea\", \"plan\"]], \"carl\", \"plan\")", "[\"carl\",\"leads\",\"team\",\"tea\",\"plan\"]", () => may([["carl", "leads"], ["leads", "team"], ["team", "tea"], ["tea", "plan"]], "carl", "plan"));
  await bbCheck("may([[\"carl\", \"leads\"], [\"team\", \"tea\"], [\"tea\", \"plan\"]], \"carl\", \"plan\")", "null", () => may([["carl", "leads"], ["team", "tea"], ["tea", "plan"]], "carl", "plan"));
  await bbCheck("may([[\"a\", \"g\"], [\"g\", \"h\"], [\"h\", \"g\"], [\"h\", \"d\"]], \"a\", \"d\")", "[\"a\",\"g\",\"h\",\"d\"]", () => may([["a", "g"], ["g", "h"], ["h", "g"], ["h", "d"]], "a", "d"));
  await bbCheck("may([[\"a\", \"z\"], [\"a\", \"b\"], [\"z\", \"d\"], [\"b\", \"d\"]], \"a\", \"d\")", "[\"a\",\"b\",\"d\"]", () => may([["a", "z"], ["a", "b"], ["z", "d"], ["b", "d"]], "a", "d"));
  await bbCheck("may([[\"a\", \"b\"], [\"b\", \"c\"], [\"c\", \"d\"], [\"a\", \"z\"], [\"z\", \"d\"]], \"a\", \"d\")", "[\"a\",\"z\",\"d\"]", () => may([["a", "b"], ["b", "c"], ["c", "d"], ["a", "z"], ["z", "d"]], "a", "d"));
  await bbCheck("may([[\"g\", \"h\"], [\"h\", \"g\"]], \"a\", \"g\")", "null", () => may([["g", "h"], ["h", "g"]], "a", "g"));
}
bbMain();
