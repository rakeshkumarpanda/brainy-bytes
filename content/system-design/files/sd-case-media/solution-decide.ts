// 8.8 Design video streaming and file sync
// Assignment: The decision of a sync program. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-decide.ts (Node.js 22.18 or newer).

type Folder = Record<string, string>;                 // path -> content

function decide(laptop: Folder, base: Folder, server: Folder): Record<string, string> {
  const actions: Record<string, string> = {};
  for (const path of Object.keys({ ...laptop, ...base, ...server }).sort()) {
    const here = laptop[path], old = base[path], there = server[path];
    if (here === there) continue;
    if (there === old) {                              // only the laptop has changed it
      actions[path] = here !== undefined ? "up" : "delete on server";
    } else if (here === old) {                        // only the server has changed it
      actions[path] = there !== undefined ? "down" : "delete on laptop";
    } else if (here === undefined) {
      actions[path] = "down";
    } else if (there === undefined) {
      actions[path] = "up";
    } else {
      actions[path] = "conflict";
    }
  }
  return actions;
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
  await bbCheck("decide({ a: \"1\" }, { a: \"1\" }, {})", "{\"a\":\"delete on laptop\"}", () => decide({ a: "1" }, { a: "1" }, {}));
  await bbCheck("decide({ a: \"1\" }, {}, {})", "{\"a\":\"up\"}", () => decide({ a: "1" }, {}, {}));
  await bbCheck("decide({ a: \"2\", b: \"x\" }, { a: \"1\", b: \"x\" }, { a: \"3\", b: \"y\" })", "{\"a\":\"conflict\",\"b\":\"down\"}", () => decide({ a: "2", b: "x" }, { a: "1", b: "x" }, { a: "3", b: "y" }));
  await bbCheck("decide({}, { a: \"1\", c: \"1\" }, { a: \"2\", c: \"1\" })", "{\"a\":\"down\",\"c\":\"delete on server\"}", () => decide({}, { a: "1", c: "1" }, { a: "2", c: "1" }));
}
bbMain();
