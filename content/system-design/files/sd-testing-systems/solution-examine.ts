// 6.9 Testing distributed systems
// Assignment: The examiner. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-examine.ts (Node.js 22.18 or newer).

type Answer = "ok" | "refused" | "unknown";
type Verdict = { lost: number[]; invented: number[]; double: number[] };

function examine(history: [key: number, answer: Answer][], final: number[]): Verdict {
  const answers = new Map(history);
  const sent = [...answers.keys()].sort((a, b) => a - b);
  const there = [...new Set(final)].sort((a, b) => a - b);
  return {
    lost: sent.filter((k) => answers.get(k) === "ok" && !there.includes(k)),
    invented: there.filter((k) => !["ok", "unknown"].includes(answers.get(k) ?? "never sent")),
    double: there.filter((k) => final.indexOf(k) !== final.lastIndexOf(k)),
  };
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
  await bbCheck("examine([[1, \"ok\"], [2, \"unknown\"], [3, \"ok\"]], [1, 3])", "{\"lost\":[],\"invented\":[],\"double\":[]}", () => examine([[1, "ok"], [2, "unknown"], [3, "ok"]], [1, 3]));
  await bbCheck("examine([[1, \"ok\"], [2, \"unknown\"], [3, \"ok\"]], [1, 2])", "{\"lost\":[3],\"invented\":[],\"double\":[]}", () => examine([[1, "ok"], [2, "unknown"], [3, "ok"]], [1, 2]));
  await bbCheck("examine([[1, \"refused\"], [2, \"ok\"]], [1, 2, 2, 9])", "{\"lost\":[],\"invented\":[1,9],\"double\":[2]}", () => examine([[1, "refused"], [2, "ok"]], [1, 2, 2, 9]));
  await bbCheck("examine([], [])", "{\"lost\":[],\"invented\":[],\"double\":[]}", () => examine([], []));
}
bbMain();
