//== starter
type Request = { method: string; path: string; query: string; headers: Record<string, string>; body: string };

function parseRequest(raw: string): Request {
  // your code here
  return { method: "", path: "", query: "", headers: {}, body: "" };
}
//== solution
type Request = { method: string; path: string; query: string; headers: Record<string, string>; body: string };

// Splits a text at the first place where the mark appears.
function cut(text: string, mark: string): [string, string] {
  const at = text.indexOf(mark);
  return at < 0 ? [text, ""] : [text.slice(0, at), text.slice(at + mark.length)];
}

function parseRequest(raw: string): Request {
  const [head, body] = cut(raw, "\r\n\r\n");
  const [first, ...rest] = head.split("\r\n");
  const [method, target] = first.split(" ");
  const [path, query] = cut(target, "?");
  const headers: Record<string, string> = {};
  for (const line of rest) {
    const [name, value] = cut(line, ":");
    headers[name.trim().toLowerCase()] = value.trim();
  }
  return { method, path, query, headers, body };
}
//== tests
parseRequest("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n")
parseRequest("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas")
parseRequest("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").headers
