// 5.1 Logs, Kafka and brokers
// Assignment: What a crash repeats. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-repeat.ts (Node.js 22.18 or newer).

function handled(total: number, every: number, crashes: number[]): number[] {
  const times: number[] = new Array(total).fill(0);
  let saved = 0;
  for (const crash of [...crashes, Infinity]) {               // the last run never crashes
    let place = saved;
    for (let done = 1; place < total; done++) {
      times[place] += 1;
      place += 1;
      if (done === crash) break;                              // the work is done, and the place is not saved yet
      if (done % every === 0) saved = place;
      if (place === total) return times;
    }
  }
  return times;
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
  await bbCheck("handled(5, 2, [])", "[1,1,1,1,1]", () => handled(5, 2, []));
  await bbCheck("handled(5, 2, [3])", "[1,1,2,1,1]", () => handled(5, 2, [3]));
  await bbCheck("handled(6, 3, [2, 2])", "[3,3,1,1,1,1]", () => handled(6, 3, [2, 2]));
  await bbCheck("handled(6, 1, [2])", "[1,2,1,1,1,1]", () => handled(6, 1, [2]));
  await bbCheck("handled(4, 10, [4, 4])", "[3,3,3,3]", () => handled(4, 10, [4, 4]));
  await bbCheck("handled(3, 2, [9])", "[1,1,1]", () => handled(3, 2, [9]));
}
bbMain();
