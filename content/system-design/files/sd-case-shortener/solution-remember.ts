// 8.1 URL shortener and pastebin
// Assignment: May the browser remember it?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-remember.ts (Node.js 22.18 or newer).

function keep(status: number, cacheControl: string): number | null {
  const parts = cacheControl.split(",").map((part) => part.trim().toLowerCase());
  if (parts.includes("no-store") || parts.includes("no-cache")) return 0;
  const age = parts.find((part) => part.startsWith("max-age="));
  if (age !== undefined) return Number(age.slice("max-age=".length));
  return status === 301 || status === 308 ? null : 0;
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
  await bbCheck("keep(301, \"\")", "null", () => keep(301, ""));
  await bbCheck("keep(302, \"\")", "0", () => keep(302, ""));
  await bbCheck("keep(302, \"private, max-age=90\")", "90", () => keep(302, "private, max-age=90"));
  await bbCheck("keep(301, \"no-store\")", "0", () => keep(301, "no-store"));
  await bbCheck("keep(308, \"max-age=0\")", "0", () => keep(308, "max-age=0"));
  await bbCheck("keep(301, \"Public, Max-Age=60\")", "60", () => keep(301, "Public, Max-Age=60"));
}
bbMain();
