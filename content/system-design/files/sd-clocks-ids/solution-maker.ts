// 4.2 Time, order and unique ids
// Assignment: An id maker for a clock that goes back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-maker.ts (Node.js 22.18 or newer).

function makeIds(times: number[], machine: number, patience: number): (number | null)[] {
  let last = -1, counter = 0;
  const out: (number | null)[] = [];
  for (const now of times) {
    if (last - now > patience) {
      out.push(null);
      continue;
    }
    if (now > last) {
      last = now;
      counter = 0;
    } else {
      counter++;
      if (counter === 16) {
        last++;
        counter = 0;
      }
    }
    out.push(last * 1024 + machine * 16 + counter);
  }
  return out;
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
  await bbCheck("makeIds([5, 5, 6], 3, 0)", "[5168,5169,6192]", () => makeIds([5, 5, 6], 3, 0));
  await bbCheck("makeIds([10, 8, 10], 0, 5)", "[10240,10241,10242]", () => makeIds([10, 8, 10], 0, 5));
  await bbCheck("makeIds([10, 2, 11], 0, 5)", "[10240,null,11264]", () => makeIds([10, 2, 11], 0, 5));
  await bbCheck("makeIds(Array(18).fill(1), 1, 1).slice(-3)", "[1055,2064,2065]", () => makeIds(Array(18).fill(1), 1, 1).slice(-3));
  await bbCheck("new Set(makeIds(Array(100).fill(1), 1, 99)).size", "100", () => new Set(makeIds(Array(100).fill(1), 1, 99)).size);
}
bbMain();
