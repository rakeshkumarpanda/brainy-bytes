//@note The servers are node:http, and each service calls the next one with fetch. All four live in one process, and while one of them waits, the event loop serves the others.
// Three small services on real sockets. Each one passes on the header traceparent and reports its own span.
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import http from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
//@ The form of the header, written as a pattern. Anything else is ignored.
const FORM = /^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$/;

type Span = { trace: string; id: string; parent: string | null; name: string; start: number; ms: number };
const spans: Span[] = [];                               // stands for the store of the tracing system

type Name = "gateway" | "orders" | "stock" | "payment";
const plan: Record<Name, [offset: number, workMs: number, calls: Name[]]> = {
  gateway: [0, 20, ["orders"]], orders: [1, 30, ["stock", "payment"]], stock: [2, 40, []], payment: [3, 160, []],
};

async function serve(name: Name): Promise<http.Server> {
  const [offset, workMs, calls] = plan[name];
  const server = http.createServer(async (request, response) => {
    const found = FORM.exec(String(request.headers.traceparent));
    //@ Keep the trace id of the caller, or invent one at the beginning of the journey.
    const [trace, parent, flags] = found ? found.slice(1) : [randomBytes(16).toString("hex"), null, "01"];
    //@ A new span id for the work of this service.
    const me = randomBytes(8).toString("hex"), start = performance.now();
    await sleep(workMs);
    for (const other of calls) {                        // one after the other
      //@ Pass it on, with the own span id as the parent of the next one.
      const headers = { traceparent: `00-${trace}-${me}-${flags}` };
      await (await fetch(`http://127.0.0.1:${PORT + plan[other][0]}/`, { headers })).text();
    }
    //@ The report. It is sent when the work is done, so the last service reports first.
    spans.push({ trace: trace!, id: me, parent, name, start, ms: performance.now() - start });
    response.end();
  });
  await once(server.listen(PORT + offset, "127.0.0.1"), "listening");
  return server;
}

async function ask(headers: Record<string, string>): Promise<void> {
  spans.length = 0;
  await (await fetch(`http://127.0.0.1:${PORT}/`, { headers })).text();
}

const tens = (ms: number) => String(Math.round(ms / 10) * 10).padStart(3);

//@ The tree is built from the field parent alone.
function show(parent: string | null, depth: number, zero: number): void {
  for (const s of spans.filter((s) => s.parent === parent).sort((a, b) => a.start - b.start)) {
    console.log(`${("  ".repeat(depth) + s.name).padEnd(16)} starts at ${tens(s.start - zero)} ms, takes about ${tens(s.ms)} ms`);
    show(s.id, depth + 1, zero);
  }
}

const traces = () => new Set(spans.map((s) => s.trace));

const servers = [await serve("gateway"), await serve("orders"), await serve("stock"), await serve("payment")];
await ask({});                                          // once for nothing, so that all code is loaded
await ask({});
console.log("spans reported:", spans.map((s) => s.name));
console.log("different trace ids:", traces().size);
show(null, 0, Math.min(...spans.map((s) => s.start)));
await ask({ traceparent: "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01" });
console.log("a caller with a trace of its own:", [...traces()]);
await ask({ traceparent: `00-${"Z".repeat(32)}-00f067aa0ba902b7-01` });
console.log("a broken header: trace id starts anew:", traces().size === 1 && !spans[0].trace.includes("Z"));
for (const server of servers) server.close();
