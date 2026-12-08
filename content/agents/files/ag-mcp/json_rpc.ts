// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx json_rpc.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// The same JSON-RPC idea with types: a request goes in, a result or an error comes out.
type RpcRequest = { jsonrpc: "2.0"; id: number; method: string; params?: { name: string; arguments: Record<string, string> } };
type RpcResponse = { jsonrpc: "2.0"; id: number; result?: unknown; error?: { code: number; message: string } };

const tools: Record<string, (args: Record<string, string>) => string> = {
  get_forecast: (a) => (a.city.toLowerCase() === "kochi" ? "80% chance of rain" : "50% chance of rain"),
};

function handle(req: RpcRequest): RpcResponse {
  if (req.method === "tools/list") return { jsonrpc: "2.0", id: req.id, result: Object.keys(tools) };
  if (req.method === "tools/call" && req.params) {
    const fn = tools[req.params.name];
    if (!fn) return { jsonrpc: "2.0", id: req.id, error: { code: -32602, message: "Unknown tool" } };
    return { jsonrpc: "2.0", id: req.id, result: fn(req.params.arguments) };
  }
  return { jsonrpc: "2.0", id: req.id, error: { code: -32601, message: "Method not found" } };
}

console.log(JSON.stringify(handle({ jsonrpc: "2.0", id: 1, method: "tools/list" })));
console.log(JSON.stringify(handle({ jsonrpc: "2.0", id: 2, method: "tools/call", params: { name: "get_forecast", arguments: { city: "Kochi" } } })));
console.log(JSON.stringify(handle({ jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "book_taxi", arguments: {} } })));
