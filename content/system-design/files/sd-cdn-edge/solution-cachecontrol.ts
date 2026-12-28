// 2.3 CDNs and the edge
// Assignment: Read the label like an edge server. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-cachecontrol.ts (Node.js 22.18 or newer).

function edgeTtl(header: string): number {
  const words = new Map<string, string>();
  for (const part of header.toLowerCase().split(",")) {
    const [name, value = ""] = part.trim().split("=");
    words.set(name, value);
  }
  if (["private", "no-store", "no-cache"].some(word => words.has(word))) return 0;
  return Number(words.get("s-maxage") ?? words.get("max-age") ?? 0);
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
  await bbCheck("edgeTtl(\"public, max-age=10, s-maxage=60\")", "60", () => edgeTtl("public, max-age=10, s-maxage=60"));
  await bbCheck("edgeTtl(\"Max-Age=300\")", "300", () => edgeTtl("Max-Age=300"));
  await bbCheck("edgeTtl(\"private, max-age=600\")", "0", () => edgeTtl("private, max-age=600"));
  await bbCheck("edgeTtl(\"max-age=60, no-cache\")", "0", () => edgeTtl("max-age=60, no-cache"));
  await bbCheck("edgeTtl(\"\")", "0", () => edgeTtl(""));
}
bbMain();
