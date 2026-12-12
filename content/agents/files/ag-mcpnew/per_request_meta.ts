// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx per_request_meta.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Every 2026-07-28 request carries its own version and capabilities, so any server copy can answer it alone.
type Meta = { protocolVersion: string; clientCapabilities: { elicitation?: object } };
type Reply = { result?: { resultType: "complete" | "input_required"; text?: string }; error?: { code: number; message: string } };

const SUPPORTED = ["2025-11-25", "2026-07-28"];

function handle(tool: string, meta: Meta): Reply {
  if (!SUPPORTED.includes(meta.protocolVersion)) {
    return { error: { code: -32022, message: `unsupported version, try one of ${SUPPORTED.join(", ")}` } };
  }
  if (tool === "delete_files" && !meta.clientCapabilities.elicitation) {
    return { error: { code: -32021, message: "this tool needs the elicitation capability" } };
  }
  return { result: tool === "delete_files" ? { resultType: "input_required" } : { resultType: "complete", text: "on shelf" } };
}

console.log(JSON.stringify(handle("book_status", { protocolVersion: "2026-07-28", clientCapabilities: {} })));
console.log(JSON.stringify(handle("book_status", { protocolVersion: "2024-11-05", clientCapabilities: {} })));
console.log(JSON.stringify(handle("delete_files", { protocolVersion: "2026-07-28", clientCapabilities: {} })));
console.log(JSON.stringify(handle("delete_files", { protocolVersion: "2026-07-28", clientCapabilities: { elicitation: {} } })));
