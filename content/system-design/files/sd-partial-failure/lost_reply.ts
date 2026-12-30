// 4.1 The trouble with distributed systems
// Program "lost_reply" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node lost_reply.ts (Node.js 22.18 or newer).

// The money moves, and the answer gets lost. What does the client know, and what may it do?
import { once } from "node:events";
import http from "node:http";
import net from "node:net";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const balance = { asha: 1000 };
const answers = new Map<string, string>();     // request key -> the answer that was given for it
const loseReply = new Set<number>();
let seen = 0;

const server = http.createServer(async (request, response) => {
  const number = ++seen;
  let body = "";
  for await (const piece of request) body += piece;
  const order: { amount: number } = JSON.parse(body);
  const key = request.headers["request-key"]?.toString();
  let text = key && answers.get(key);
  if (!text) {
    balance.asha -= order.amount;
    text = JSON.stringify({ left: balance.asha });
    if (key) answers.set(key, text);
  }
  if (loseReply.has(number)) {
    request.socket.destroy();
    return;
  }
  response.end(text);
});

async function pay(amount: number, key?: string): Promise<string> {
  const headers: Record<string, string> = { connection: "close" };
  if (key) headers["request-key"] = key;
  try {
    const answer = await fetch(`http://127.0.0.1:${PORT}/pay`, {
      method: "POST",
      headers,
      body: JSON.stringify({ amount }),
      signal: AbortSignal.timeout(2000),
    });
    return "answer " + (await answer.text());
  } catch (error) {
    const reason = error as Error & { cause?: Error };
    return `no answer (${reason.cause?.message ?? reason.message})`;
  }
}

await once(server.listen(PORT, "127.0.0.1"), "listening");

try {
  await once(net.connect(PORT + 1, "127.0.0.1"), "connect");
} catch (error) {
  if ((error as NodeJS.ErrnoException).code !== "ECONNREFUSED") throw error;
  console.log("1. never reached:   refused, so nothing happened. Balance", balance.asha);
}

loseReply.add(1);
console.log("2. pay 100:        ", await pay(100), "| balance on the server", balance.asha);
console.log("   tried again:    ", await pay(100), "| balance on the server", balance.asha);

balance.asha = 1000;
loseReply.add(3);
console.log("3. pay 100 with key", await pay(100, "order-7"), "| balance on the server", balance.asha);
console.log("   tried again:    ", await pay(100, "order-7"), "| balance on the server", balance.asha);
console.log("   a new order:    ", await pay(100, "order-8"), "| balance on the server", balance.asha);
server.close();
