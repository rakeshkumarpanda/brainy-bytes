// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx registry.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A tool registry in TypeScript: each tool carries its schema, and inputs are checked before running.
type Schema = { [field: string]: { type: "string" | "number"; required?: boolean; pattern?: RegExp } };
type Tool = { name: string; description: string; schema: Schema; run: (a: Record<string, unknown>) => string };

const NAME_RULE = /^[a-zA-Z0-9_-]{1,128}$/;

const trainStatus: Tool = {
  name: "railway_train_status",
  description: "Live running status and delay of a train. Use for 'is my train late'. Not for fares.",
  schema: { train_number: { type: "string", required: true, pattern: /^\d{5}$/ } },
  run: (a) => `${a.train_number} is 12 minutes late`,
};

function call(tool: Tool, input: Record<string, unknown>): string {
  if (!NAME_RULE.test(tool.name)) return "error: bad tool name";
  for (const [field, rule] of Object.entries(tool.schema)) {
    const v = input[field];
    if (v === undefined) { if (rule.required) return `error: ${field} is required`; continue; }
    if (typeof v !== rule.type) return `error: ${field} must be a ${rule.type}`;
    if (rule.pattern && !rule.pattern.test(String(v))) return `error: ${field} has the wrong format`;
  }
  return tool.run(input);
}

console.log(call(trainStatus, { train_number: "12127" }));
console.log(call(trainStatus, { train_number: 12127 }));
console.log(call(trainStatus, { train_number: "121" }));
console.log(call(trainStatus, {}));
