// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "breaking" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node breaking.ts (Node.js 22.18 or newer).

// A tiny guard for an API. It compares two versions of the contract and names every change that can break a client.
type RequestField = { type: string; needed: boolean };
type Contract = { request: Record<string, RequestField>; answer: Record<string, string> };
type Change = { breaks: boolean; text: string };

const before: Contract = {
  request: { cups: { type: "int", needed: true }, note: { type: "text", needed: false } },
  answer: { id: "int", state: "text", verified: "bool" },
};
const after: Contract = {
  request: {
    cups: { type: "int", needed: true },
    note: { type: "text", needed: false },
    town: { type: "text", needed: true },
    gift: { type: "bool", needed: false },
  },
  answer: { id: "text", state: "text", status: "text" },
};

function compare(before: Contract, after: Contract): Change[] {
  const found: Change[] = [];
  for (const [name, { needed }] of Object.entries(after.request)) {
    if (!(name in before.request)) {
      found.push({ breaks: needed, text: `request: new field ${name}, ${needed ? "required" : "optional"}` });
    } else if (needed && !before.request[name].needed) {
      found.push({ breaks: true, text: `request: ${name} became required` });
    }
  }
  for (const [name, type] of Object.entries(before.answer)) {
    if (!(name in after.answer)) {
      found.push({ breaks: true, text: `answer: ${name} is gone` });
    } else if (after.answer[name] !== type) {
      found.push({ breaks: true, text: `answer: ${name} was ${type}, is ${after.answer[name]}` });
    }
  }
  for (const name of Object.keys(after.answer)) {
    if (!(name in before.answer)) found.push({ breaks: false, text: `answer: new field ${name}` });
  }
  return found;
}

const changes = compare(before, after);
for (const { breaks, text } of changes) console.log(breaks ? "BREAKS" : "ok    ", text);
console.log("the build", changes.some((change) => change.breaks) ? "stops" : "goes on");
