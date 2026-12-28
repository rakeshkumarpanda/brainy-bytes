// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: The chair lift with a limited memory. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-lift.ts (Node.js 22.18 or newer).

function serve(requests: [prompt: number, answer: number][], blocks: number): number[] {
  const ready: number[] = requests.map(() => 0);
  const running = new Map<number, number>();         // number of the request -> blocks it holds
  let next = 0, step = 0;
  while (next < requests.length || running.size > 0) {
    step += 1;
    let free = blocks - running.size;                // every running request takes one more block now
    for (const held of running.values()) free -= held;
    while (next < requests.length && requests[next][0] + 1 <= free) {
      running.set(next, requests[next][0]);
      free -= requests[next][0] + 1;
      next += 1;
    }
    for (const [i, held] of running) {
      const [prompt, answer] = requests[i];
      if (held + 1 === prompt + answer) {
        ready[i] = step;
        running.delete(i);
      } else {
        running.set(i, held + 1);
      }
    }
  }
  return ready;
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
  await bbCheck("serve([[2, 1], [2, 2], [2, 1]], 6)", "[1,2,3]", () => serve([[2, 1], [2, 2], [2, 1]], 6));
  await bbCheck("serve([[4, 2], [4, 1], [1, 1]], 6)", "[2,3,4]", () => serve([[4, 2], [4, 1], [1, 1]], 6));
  await bbCheck("serve([[1, 1], [1, 1], [1, 1]], 100)", "[1,1,1]", () => serve([[1, 1], [1, 1], [1, 1]], 100));
  await bbCheck("serve([], 5)", "[]", () => serve([], 5));
}
bbMain();
