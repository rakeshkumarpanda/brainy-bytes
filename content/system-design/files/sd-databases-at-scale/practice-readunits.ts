// 3.7 Databases at scale
// Assignment: A table that charges for reading. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-readunits.ts (Node.js 22.18 or newer).

type Options = {
  prefix?: string;
  newest?: boolean;
  limit?: number;
  strong?: boolean;
  where?: (sk: string) => boolean;
};

class Table {
  put(pk: string, sk: string, size: number): void {
    // your code here
  }

  query(pk: string, options: Options = {}): [string[], number] {
    // your code here
    return [[], 0];
  }
}

function demo(): Table {
  const t = new Table();
  for (let n = 1; n < 10; n++) t.put("c1", `ORDER#${n}`, 1000);
  t.put("c1", "PROFILE", 200);
  t.put("c2", "ORDER#1", 9000);
  return t;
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
  await bbCheck("demo().query(\"c1\", { prefix: \"PROFILE\", strong: true })", "[[\"PROFILE\"],1]", () => demo().query("c1", { prefix: "PROFILE", strong: true }));
  await bbCheck("demo().query(\"c1\", { prefix: \"ORDER#\", newest: true, limit: 3 })", "[[\"ORDER#9\",\"ORDER#8\",\"ORDER#7\"],0.5]", () => demo().query("c1", { prefix: "ORDER#", newest: true, limit: 3 }));
  await bbCheck("demo().query(\"c1\", { prefix: \"ORDER#\", strong: true })[1]", "3", () => demo().query("c1", { prefix: "ORDER#", strong: true })[1]);
  await bbCheck("demo().query(\"c1\", { prefix: \"ORDER#\", strong: true, where: sk => sk.endsWith(\"4\") })", "[[\"ORDER#4\"],3]", () => demo().query("c1", { prefix: "ORDER#", strong: true, where: sk => sk.endsWith("4") }));
  await bbCheck("demo().query(\"c2\", { strong: false })", "[[\"ORDER#1\"],1.5]", () => demo().query("c2", { strong: false }));
  await bbCheck("demo().query(\"nobody\", { strong: true })", "[[],1]", () => demo().query("nobody", { strong: true }));
}
bbMain();
