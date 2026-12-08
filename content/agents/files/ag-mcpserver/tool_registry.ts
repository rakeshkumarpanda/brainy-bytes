// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx tool_registry.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// A tiny tool registry with typed handlers and the four tool annotations from the MCP spec.
type Annotations = { readOnlyHint?: boolean; destructiveHint?: boolean; idempotentHint?: boolean; openWorldHint?: boolean };
type ToolDef = { description: string; annotations: Annotations; run: (args: Record<string, string>) => string };

const registry = new Map<string, ToolDef>();
function registerTool(name: string, def: ToolDef): void {
  if (!/^[a-zA-Z0-9_-]{1,128}$/.test(name)) throw new Error(`bad tool name: ${name}`);
  registry.set(name, def);
}

registerTool("book_status", { description: "Is a book on the shelf?", annotations: { readOnlyHint: true }, run: (a) => `${a.title}: on shelf` });
registerTool("cancel_hold", { description: "Cancel a hold on a book.", annotations: { destructiveHint: true, idempotentHint: true }, run: (a) => `hold on ${a.title} cancelled` });

for (const [name, def] of registry) {
  const ask = def.annotations.readOnlyHint ? "run freely" : "ask the user first";
  console.log(`${name}: ${ask} -> ${def.run({ title: "Gitanjali" })}`);
}
try { registerTool("book status", { description: "x", annotations: {}, run: () => "" }); } catch (e) { console.log((e as Error).message); }
