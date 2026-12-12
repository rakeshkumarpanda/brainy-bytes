// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx rpc.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// An A2A JSON-RPC exchange with a tiny in-page hotel agent. Real calls go over HTTPS to the URL in the Agent Card.
type Part = { text: string };
type Msg = { messageId: string; role: "ROLE_USER" | "ROLE_AGENT"; parts: Part[]; taskId?: string };
type Task = { id: string; status: { state: string; message?: Msg }; artifacts: { name: string; parts: Part[] }[] };
type RpcCall = { jsonrpc: "2.0"; id: number; method: "SendMessage"; params: { message: Msg } };

const tasks = new Map<string, Task>();

function hotelServer(call: RpcCall): Task {
  const m = call.params.message;
  const text = m.parts.map((p) => p.text).join(" ");
  if (!m.taskId) {
    const t: Task = { id: "task-7781", status: { state: "TASK_STATE_INPUT_REQUIRED", message: { messageId: "a1", role: "ROLE_AGENT", parts: [{ text: "Breakfast included? (+400)" }] } }, artifacts: [] };
    tasks.set(t.id, t);
    return t;
  }
  const t = tasks.get(m.taskId)!;
  const price = /yes/i.test(text) ? 6300 : 5900;
  t.status = { state: "TASK_STATE_COMPLETED" };
  t.artifacts.push({ name: "booking", parts: [{ text: `HB-7781, 2 nights, ${price} a night` }] });
  return t;
}

let id = 1;
const send = (text: string, taskId?: string): Task =>
  hotelServer({ jsonrpc: "2.0", id: id++, method: "SendMessage", params: { message: { messageId: `m${id}`, role: "ROLE_USER", parts: [{ text }], taskId } } });

const first = send("Book a double room in Jaipur, 12 to 14 Jan, under 6000 a night");
console.log(first.status.state, "->", first.status.message?.parts[0].text);
const done = send("Yes, with breakfast", first.id);
console.log(done.status.state, "->", done.artifacts[0].parts[0].text);
