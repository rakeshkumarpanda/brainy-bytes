// 4.2 Time, order and unique ids
// Assignment: Throw away only what is really old. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-siblings.ts (Node.js 22.18 or newer).

type Clock = Record<string, number>;

function relation(a: Clock, b: Clock): string {
  const names = Object.keys({ ...a, ...b });
  const less = names.every(n => (a[n] ?? 0) <= (b[n] ?? 0));
  const more = names.every(n => (a[n] ?? 0) >= (b[n] ?? 0));
  if (less && more) return "equal";
  return less ? "before" : more ? "after" : "concurrent";
}

function keep(versions: [clock: Clock, value: string][]): string[] {
  const good: string[] = [];
  for (const [i, [clock, value]] of versions.entries()) {
    const older = versions.some(([other]) => relation(clock, other) === "before");
    const twin = versions.slice(0, i).some(([other]) => relation(clock, other) === "equal");
    if (!older && !twin) good.push(value);
  }
  return good;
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
  await bbCheck("relation({ p: 1 }, { p: 2 })", "\"before\"", () => relation({ p: 1 }, { p: 2 }));
  await bbCheck("relation({ p: 2 }, { p: 1, l: 1 })", "\"concurrent\"", () => relation({ p: 2 }, { p: 1, l: 1 }));
  await bbCheck("relation({ p: 1, l: 0 }, { p: 1 })", "\"equal\"", () => relation({ p: 1, l: 0 }, { p: 1 }));
  await bbCheck("keep([[{ p: 1 }, \"milk\"], [{ p: 2 }, \"tea\"], [{ p: 1, l: 1 }, \"rice\"]])", "[\"tea\",\"rice\"]", () => keep([[{ p: 1 }, "milk"], [{ p: 2 }, "tea"], [{ p: 1, l: 1 }, "rice"]]));
  await bbCheck("keep([[{ p: 2, l: 1 }, \"all\"], [{ p: 2 }, \"tea\"], [{ p: 1, l: 1 }, \"rice\"]])", "[\"all\"]", () => keep([[{ p: 2, l: 1 }, "all"], [{ p: 2 }, "tea"], [{ p: 1, l: 1 }, "rice"]]));
  await bbCheck("keep([[{ p: 1 }, \"a\"], [{ p: 1 }, \"b\"]])", "[\"a\"]", () => keep([[{ p: 1 }, "a"], [{ p: 1 }, "b"]]));
}
bbMain();
