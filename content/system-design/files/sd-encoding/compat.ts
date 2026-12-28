// 3.4 Encoding and schema evolution
// Program "compat" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node compat.ts (Node.js 22.18 or newer).

// Which programs must be updated first? We try every pair of writer and reader.
type Schema = Record<string, { kind: "int" | "string"; hasDefault?: boolean }>;

// Says why the reader cannot use the data of the writer, or null if it can.
function problem(writer: Schema, reader: Schema): string | null {
  for (const [name, { kind, hasDefault }] of Object.entries(reader)) {
    if (!(name in writer)) {
      if (!hasDefault) return `${name} is missing and has no default`;
    } else if (writer[name].kind !== kind) {
      return `${name} was ${writer[name].kind}, now ${kind}`;
    }
  }
  return null;
}

const v1: Schema = { id: { kind: "int" }, email: { kind: "string" } };
const changes: Record<string, Schema> = {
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
