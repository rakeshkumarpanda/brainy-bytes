// 1.1 What happens when you open a link
// Assignment: Read an HTTP request. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-parsereq.ts (Node.js 22.18 or newer).

type Request = { method: string; path: string; query: string; headers: Record<string, string>; body: string };

function parseRequest(raw: string): Request {
  // your code here
  return { method: "", path: "", query: "", headers: {}, body: "" };
}

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("parseRequest(\"GET /a?x=1 HTTP/1.1\\r\\nHost: s.example\\r\\n\\r\\n\")", "{\"method\":\"GET\",\"path\":\"/a\",\"query\":\"x=1\",\"headers\":{\"host\":\"s.example\"},\"body\":\"\"}", () => parseRequest("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n"));
  await bbCheck("parseRequest(\"POST /orders HTTP/1.1\\r\\nHost: s\\r\\nContent-Type: text/plain\\r\\n\\r\\ntwo pizzas\")", "{\"method\":\"POST\",\"path\":\"/orders\",\"query\":\"\",\"headers\":{\"host\":\"s\",\"content-type\":\"text/plain\"},\"body\":\"two pizzas\"}", () => parseRequest("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas"));
  await bbCheck("parseRequest(\"DELETE /x HTTP/1.1\\r\\nX-Id:   7  \\r\\n\\r\\n\").headers", "{\"x-id\":\"7\"}", () => parseRequest("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").headers);
}
bbMain();
