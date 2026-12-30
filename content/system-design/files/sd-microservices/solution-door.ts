// 6.8 Monolith to microservices and back
// Assignment: Which program does the customer meet. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-door.ts (Node.js 22.18 or newer).

function route(path: string, user: number, plan: Record<string, number>): "old" | "new" {
  const fitting = Object.keys(plan).filter((p) => path.startsWith(p));
  if (fitting.length === 0) return "old";
  const longest = fitting.reduce((a, b) => (b.length > a.length ? b : a));
  return user % 100 < plan[longest] ? "new" : "old";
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
  await bbCheck("route(\"/price/7\", 105, {\"/price\": 10})", "\"new\"", () => route("/price/7", 105, {"/price": 10}));
  await bbCheck("route(\"/price/7\", 110, {\"/price\": 10})", "\"old\"", () => route("/price/7", 110, {"/price": 10}));
  await bbCheck("route(\"/price/students\", 5, {\"/price\": 100, \"/price/students\": 0})", "\"old\"", () => route("/price/students", 5, {"/price": 100, "/price/students": 0}));
  await bbCheck("route(\"/basket\", 5, {\"/price\": 100})", "\"old\"", () => route("/basket", 5, {"/price": 100}));
  await bbCheck("route(\"/basket\", 99, {\"/\": 100})", "\"new\"", () => route("/basket", 99, {"/": 100}));
}
bbMain();
