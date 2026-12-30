// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: A budget with loans. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-loans.ts (Node.js 22.18 or newer).

type Event = [kind: "ask" | "done", id: string, tokens: number];

function budget(limit: number, events: Event[]): [passed: string[], used: number, lent: number] {
  const loans = new Map<string, number>();
  const passed: string[] = [];
  let used = 0, lent = 0;
  for (const [kind, id, tokens] of events) {
    const loan = loans.get(id);
    if (kind === "ask") {
      if (used + lent + tokens <= limit) {
        loans.set(id, tokens);
        lent += tokens;
        passed.push(id);
      }
    } else if (loan !== undefined) {
      loans.delete(id);
      lent -= loan;
      used += tokens;
    }
  }
  return [passed, used, lent];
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
  await bbCheck("budget(100, [[\"ask\", \"a\", 60], [\"ask\", \"b\", 60], [\"done\", \"a\", 30], [\"ask\", \"c\", 60]])", "[[\"a\",\"c\"],30,60]", () => budget(100, [["ask", "a", 60], ["ask", "b", 60], ["done", "a", 30], ["ask", "c", 60]]));
  await bbCheck("budget(100, [[\"ask\", \"a\", 100], [\"done\", \"a\", 10], [\"done\", \"a\", 10]])", "[[\"a\"],10,0]", () => budget(100, [["ask", "a", 100], ["done", "a", 10], ["done", "a", 10]]));
  await bbCheck("budget(50, [[\"ask\", \"a\", 51], [\"done\", \"a\", 40]])", "[[],0,0]", () => budget(50, [["ask", "a", 51], ["done", "a", 40]]));
  await bbCheck("budget(10, [])", "[[],0,0]", () => budget(10, []));
}
bbMain();
