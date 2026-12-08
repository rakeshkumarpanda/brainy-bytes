// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx stdio_framing.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// stdio delivers bytes in chunks. A chunk can end in the middle of a message, so keep a buffer.
let buffer = "";
const messages: { id: number }[] = [];

function onChunk(chunk: string): void {
  buffer += chunk;
  let nl = buffer.indexOf("\n");
  while (nl >= 0) {
    const line = buffer.slice(0, nl);
    buffer = buffer.slice(nl + 1);
    if (line.trim()) messages.push(JSON.parse(line));
    nl = buffer.indexOf("\n");
  }
}

onChunk('{"jsonrpc":"2.0","id":1,"res');
console.log("after chunk 1:", messages.length, "messages, holding", buffer.length, "characters of a partial one");
onChunk('ult":{}}\n{"jsonrpc":"2.0","id":2,"result":{}}\n');
console.log("after chunk 2:", messages.map((m) => m.id));
