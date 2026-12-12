// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx harness.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// The harness loop in TypeScript with typed content blocks, like the Claude Messages API.
type TextBlock = { type: "text"; text: string };
type ToolUse = { type: "tool_use"; id: string; name: string; input: Record<string, string> };
type ToolResult = { type: "tool_result"; tool_use_id: string; content: string; is_error?: boolean };
type Reply = { stop_reason: "tool_use" | "end_turn" | "max_tokens"; content: (TextBlock | ToolUse)[] };
type Message = { role: "user" | "assistant"; content: string | (TextBlock | ToolUse | ToolResult)[] };

const scripted: Reply[] = [
  { stop_reason: "tool_use", content: [{ type: "tool_use", id: "t1", name: "calculator", input: { expr: "3*45+2*12" } }] },
  { stop_reason: "end_turn", content: [{ type: "text", text: "The total is 159 rupees." }] },
];
let call = 0;
const create = (_m: Message[]): Reply => scripted[call++];

const tools: Record<string, (i: Record<string, string>) => string> = {
  calculator: (i) => String(i.expr.split("+").map((t) => t.split("*").map(Number).reduce((a, b) => a * b)).reduce((a, b) => a + b)),
};

const messages: Message[] = [{ role: "user", content: "Total for 3 notebooks at 45 and 2 pens at 12?" }];
for (let turn = 1; turn <= 5; turn++) {
  const reply = create(messages);
  messages.push({ role: "assistant", content: reply.content });
  console.log(`turn ${turn}: stop_reason = ${reply.stop_reason}`);
  if (reply.stop_reason !== "tool_use") break;
  const results: ToolResult[] = [];
  for (const b of reply.content) {
    if (b.type === "tool_use") results.push({ type: "tool_result", tool_use_id: b.id, content: tools[b.name](b.input) });
  }
  messages.push({ role: "user", content: results });
}
const last = messages[messages.length - 1].content;
if (Array.isArray(last) && last[0].type === "text") console.log("answer:", last[0].text);
