// 1.1 What happens when you open a link
// Assignment: Read an HTTP request. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-parsereq.js (Node.js 22 or newer).

// Splits a text at the first place where the mark appears.
function cut(text, mark) {
  const at = text.indexOf(mark);
  return at < 0 ? [text, ""] : [text.slice(0, at), text.slice(at + mark.length)];
}

function parseRequest(raw) {
  const [head, body] = cut(raw, "\r\n\r\n");
  const [first, ...rest] = head.split("\r\n");
  const [method, target] = first.split(" ");
  const [path, query] = cut(target, "?");
  const headers = {};
  for (const line of rest) {
    const [name, value] = cut(line, ":");
    headers[name.trim().toLowerCase()] = value.trim();
  }
  return { method, path, query, headers, body };
}

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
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
