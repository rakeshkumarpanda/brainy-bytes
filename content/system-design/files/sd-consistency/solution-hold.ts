// 4.3 Consistency: what readers may expect
// Assignment: A copy that waits for reasons. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-hold.ts (Node.js 22.18 or newer).

type Seen = Record<string, number>;
type Message = [writer: string, number: number, seen: Seen];

function deliver(messages: Message[]): [writer: string, number: number][] {
  const shown = new Map<string, number>();                    // writer -> the last number that was shown
  const out: [string, number][] = [];
  const waiting: Message[] = [];
  const count = (writer: string): number => shown.get(writer) ?? 0;
  const free = ([writer, number, seen]: Message): boolean =>
    number === count(writer) + 1 && Object.entries(seen).every(([w, n]) => count(w) >= n);

  for (const message of messages) {
    waiting.push(message);
    let at = waiting.findIndex(free);
    while (at >= 0) {
      const [writer, number] = waiting.splice(at, 1)[0];
      shown.set(writer, number);
      out.push([writer, number]);
      at = waiting.findIndex(free);                           // one message can set free several others
    }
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
  await bbCheck("deliver([[\"asha\", 1, {}], [\"bilal\", 1, { asha: 2 }], [\"asha\", 2, {}]])", "[[\"asha\",1],[\"asha\",2],[\"bilal\",1]]", () => deliver([["asha", 1, {}], ["bilal", 1, { asha: 2 }], ["asha", 2, {}]]));
  await bbCheck("deliver([[\"asha\", 2, {}], [\"chen\", 1, {}], [\"asha\", 1, {}]])", "[[\"chen\",1],[\"asha\",1],[\"asha\",2]]", () => deliver([["asha", 2, {}], ["chen", 1, {}], ["asha", 1, {}]]));
  await bbCheck("deliver([[\"asha\", 1, {}], [\"asha\", 1, {}], [\"asha\", 2, {}]])", "[[\"asha\",1],[\"asha\",2]]", () => deliver([["asha", 1, {}], ["asha", 1, {}], ["asha", 2, {}]]));
  await bbCheck("deliver([[\"c\", 1, { b: 1 }], [\"b\", 1, { a: 1 }], [\"a\", 1, {}]])", "[[\"a\",1],[\"b\",1],[\"c\",1]]", () => deliver([["c", 1, { b: 1 }], ["b", 1, { a: 1 }], ["a", 1, {}]]));
  await bbCheck("deliver([[\"a\", 2, {}], [\"b\", 1, { a: 2 }]])", "[]", () => deliver([["a", 2, {}], ["b", 1, { a: 2 }]]));
}
bbMain();
