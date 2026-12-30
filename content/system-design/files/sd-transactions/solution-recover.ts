// 4.5 Isolation anomalies and distributed transactions
// Assignment: After the crash. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-recover.ts (Node.js 22.18 or newer).

type State = "working" | "yes" | "committed" | "aborted";

function decide(states: State[], log: "commit" | "abort" | "" | null): string {
  const yes = log === "commit" || states.includes("committed");
  const no = log === "abort" || log === "" || states.includes("aborted") || states.includes("working");
  if (yes && no) return "broken";
  return yes ? "commit" : no ? "abort" : "wait";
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
  await bbCheck("decide([\"yes\", \"yes\"], \"commit\")", "\"commit\"", () => decide(["yes", "yes"], "commit"));
  await bbCheck("decide([\"yes\", \"yes\"], \"\")", "\"abort\"", () => decide(["yes", "yes"], ""));
  await bbCheck("decide([\"yes\", \"yes\"], null)", "\"wait\"", () => decide(["yes", "yes"], null));
  await bbCheck("decide([\"yes\", \"committed\"], null)", "\"commit\"", () => decide(["yes", "committed"], null));
  await bbCheck("decide([\"yes\", \"working\"], null)", "\"abort\"", () => decide(["yes", "working"], null));
  await bbCheck("decide([\"yes\", \"aborted\"], null)", "\"abort\"", () => decide(["yes", "aborted"], null));
  await bbCheck("decide([\"committed\", \"aborted\"], null)", "\"broken\"", () => decide(["committed", "aborted"], null));
  await bbCheck("decide([\"committed\", \"yes\"], \"\")", "\"broken\"", () => decide(["committed", "yes"], ""));
  await bbCheck("decide([\"working\", \"yes\"], \"commit\")", "\"broken\"", () => decide(["working", "yes"], "commit"));
}
bbMain();
