// 1.1 What happens when you open a link
// Program "parse" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node parse.ts (Node.js 22.18 or newer).

// What a server receives: plain text lines. This parser reads an HTTP/1.1 request the way a server does.
const raw =
  "GET /menu?table=7 HTTP/1.1\r\n" +
  "Host: shop.example\r\n" +
  "Accept: text/html\r\n" +
  "Cookie: session=ab12\r\n" +
  "\r\n";

function cut(text: string, mark: string): [string, string] {
  const at = text.indexOf(mark);
  return at < 0 ? [text, ""] : [text.slice(0, at), text.slice(at + mark.length)];
}

const [head, body] = cut(raw, "\r\n\r\n");
const [first, ...rest] = head.split("\r\n");
const [method, target, version] = first.split(" ");
const [path, query] = cut(target, "?");
const headers = new Map<string, string>();
for (const line of rest) {
  const [name, value] = cut(line, ":");
  headers.set(name.trim().toLowerCase(), value.trim());
}

console.log("method :", method);
console.log("path   :", path);
console.log("query  :", query);
console.log("version:", version);
console.log("host   :", headers.get("host"));
console.log("cookie :", headers.get("cookie"));
console.log("body   :", JSON.stringify(body));
