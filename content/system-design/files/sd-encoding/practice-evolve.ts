// 3.4 Encoding and schema evolution
// Assignment: Find the changes that break a reader. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-evolve.ts (Node.js 22.18 or newer).

type Schema = Record<string, { type: string; default?: unknown }>;

function breaks(writer: Schema, reader: Schema): string[] {
  // your code here
  return [];
}

function mode(old: Schema, fresh: Schema): string {
  // your code here
  return "NONE";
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
  await bbCheck("breaks({ id: { type: \"int\" } }, { id: { type: \"int\" }, city: { type: \"string\" }, age: { type: \"int\" } })", "[\"age\",\"city\"]", () => breaks({ id: { type: "int" } }, { id: { type: "int" }, city: { type: "string" }, age: { type: "int" } }));
  await bbCheck("breaks({ id: { type: \"int\" } }, { id: { type: \"string\" }, city: { type: \"string\", default: null } })", "[\"id\"]", () => breaks({ id: { type: "int" } }, { id: { type: "string" }, city: { type: "string", default: null } }));
  await bbCheck("mode({ id: { type: \"int\" } }, { id: { type: \"int\" }, city: { type: \"string\", default: \"\" } })", "\"FULL\"", () => mode({ id: { type: "int" } }, { id: { type: "int" }, city: { type: "string", default: "" } }));
  await bbCheck("mode({ id: { type: \"int\" }, mail: { type: \"string\" } }, { id: { type: \"int\" } })", "\"BACKWARD\"", () => mode({ id: { type: "int" }, mail: { type: "string" } }, { id: { type: "int" } }));
  await bbCheck("mode({ id: { type: \"int\" } }, { id: { type: \"int\" }, mail: { type: \"string\" } })", "\"FORWARD\"", () => mode({ id: { type: "int" } }, { id: { type: "int" }, mail: { type: "string" } }));
  await bbCheck("mode({ name: { type: \"string\" } }, { full_name: { type: \"string\" } })", "\"NONE\"", () => mode({ name: { type: "string" } }, { full_name: { type: "string" } }));
}
bbMain();
