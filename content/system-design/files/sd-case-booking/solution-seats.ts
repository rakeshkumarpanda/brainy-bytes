// 8.6 Design ticket booking and flash sales
// Assignment: Holds that end by themselves. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-seats.ts (Node.js 22.18 or newer).

type Event = [minute: number, kind: "hold" | "pay", who: string];

function seats(events: Event[], length: number): boolean[] {
  let state = "free", holder = "", until = 0;
  return events.map(([minute, kind, who]) => {
    if (kind === "hold" && (state === "free" || (state === "held" && minute >= until))) {
      [state, holder, until] = ["held", who, minute + length];
      return true;
    }
    if (kind === "pay" && state === "held" && holder === who && minute < until) {
      state = "sold";
      return true;
    }
    return false;
  });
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
  await bbCheck("seats([[0, \"hold\", \"A\"], [5, \"hold\", \"B\"], [8, \"pay\", \"A\"], [20, \"hold\", \"B\"]], 10)", "[true,false,true,false]", () => seats([[0, "hold", "A"], [5, "hold", "B"], [8, "pay", "A"], [20, "hold", "B"]], 10));
  await bbCheck("seats([[0, \"hold\", \"A\"], [10, \"hold\", \"B\"], [12, \"pay\", \"A\"], [13, \"pay\", \"B\"]], 10)", "[true,true,false,true]", () => seats([[0, "hold", "A"], [10, "hold", "B"], [12, "pay", "A"], [13, "pay", "B"]], 10));
  await bbCheck("seats([[0, \"hold\", \"A\"], [12, \"pay\", \"A\"]], 10)", "[true,false]", () => seats([[0, "hold", "A"], [12, "pay", "A"]], 10));
  await bbCheck("seats([], 10)", "[]", () => seats([], 10));
}
bbMain();
