// 3.7 Databases at scale
// Assignment: A table that charges for reading. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-readunits.js (Node.js 22 or newer).

class Table {
  put(pk, sk, size) {
    // your code here
  }

  query(pk, options = {}) {
    // your code here
    return [[], 0];
  }
}

function demo() {
  const t = new Table();
  for (let n = 1; n < 10; n++) t.put("c1", `ORDER#${n}`, 1000);
  t.put("c1", "PROFILE", 200);
  t.put("c2", "ORDER#1", 9000);
  return t;
}

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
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
