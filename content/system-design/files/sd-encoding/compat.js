// 3.4 Encoding and schema evolution
// Program "compat" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node compat.js (Node.js 22 or newer).

// Which programs must be updated first? We try every pair of writer and reader.

// Says why the reader cannot use the data of the writer, or null if it can.
function problem(writer, reader) {
  for (const [name, { kind, hasDefault }] of Object.entries(reader)) {
    if (!(name in writer)) {
      if (!hasDefault) return `${name} is missing and has no default`;
    } else if (writer[name].kind !== kind) {
      return `${name} was ${writer[name].kind}, now ${kind}`;
    }
  }
  return null;
}

const v1 = { id: { kind: "int" }, email: { kind: "string" } };
const changes = {
  "add city with a default": { ...v1, city: { kind: "string", hasDefault: true } },
  "add city without a default": { ...v1, city: { kind: "string" } },
  "remove email": { id: { kind: "int" } },
  "rename email to mail": { id: { kind: "int" }, mail: { kind: "string" } },
  "change id to a string": { ...v1, id: { kind: "string" } },
};
for (const [change, v2] of Object.entries(changes)) {
  const backward = problem(v1, v2) === null;         // new reader, old data
  const forward = problem(v2, v1) === null;          // old reader, new data
  const [name, first] = backward
    ? (forward ? ["full", "any order"] : ["backward", "readers first"])
    : (forward ? ["forward", "writers first"] : ["none", "needs a plan"]);
  console.log(change.padEnd(27), name.padEnd(9), first);
}
