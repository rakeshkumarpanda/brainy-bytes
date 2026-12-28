//@note The store is a server of node:http, and the client is fetch, which Node.js has built in. The body of a request arrives in small chunks, so the store can count them and cut the connection in the middle.
//@varies The broken part can count a little more than its half, because the body arrives in chunks of up to 64 KB. The last line then says 24.6 and not 24.5.
// A small object store that accepts a file in parts. The connection breaks once, and only one part is sent again.
import { createHash } from "node:crypto";
import { once } from "node:events";
import http from "node:http";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const MB = 1024 * 1024;
const PART = 5 * MB;
const objects = new Map<string, Buffer>();                      // finished objects
const uploads = new Map<string, Map<number, Buffer>>();         // uploads that are still open
let received = 0;
const breakOnce = new Set([3]);                                 // part 3 breaks the first time

type Tag = [part: number, md5: string];

const md5 = (data: Buffer): string => createHash("md5").update(data).digest("hex");
const sha256 = (data: Buffer): string => createHash("sha256").update(data).digest("hex");

async function readAll(request: http.IncomingMessage): Promise<Buffer> {
  const chunks: Buffer[] = [];
  for await (const chunk of request) chunks.push(chunk);
  return Buffer.concat(chunks);
}

async function store(request: http.IncomingMessage, response: http.ServerResponse): Promise<void> {
  const { pathname: path, searchParams: query } = new URL(request.url!, "http://store");
  const reply = (status: number, data: string | Buffer): void => {
    response.writeHead(status).end(data);
  };

  if (request.method === "POST" && query.has("uploads")) {      // step 1: open an upload
    //@ Step one. The store opens an upload and remembers which parts arrive.
    uploads.set("u1", new Map());
    return reply(200, "u1");
  }
  if (request.method === "GET") return reply(objects.has(path) ? 200 : 404, objects.get(path) ?? "no such object");

  const id = query.get("uploadId")!;
  const parts = uploads.get(id)!;
  if (request.method === "POST") {                              // step 3: put the parts together
    const listed: Tag[] = JSON.parse(String(await readAll(request)));
    if (listed.some(([n, tag]) => !parts.has(n) || md5(parts.get(n)!) !== tag)) {
      return reply(400, "a part is missing or different");
    }
    const whole = Buffer.concat(listed.map(([n]) => parts.get(n)!));
    //@ The one moment in which the object begins to exist.
    objects.set(path, whole);
    uploads.delete(id);
    return reply(200, sha256(whole));
  }

  const n = Number(query.get("partNumber"));                    // step 2: one part, in any order
  if (breakOnce.delete(n)) {
    const half = Number(request.headers["content-length"]) / 2, { socket } = request;
    let size = 0;
    for await (const chunk of request) {
      size += chunk.length;
      //@ The accident: half of the part is read, and then the connection is closed.
      if (size >= half) break;
    }
    received += size;
    socket.destroy();                                           // half of the part has arrived, then silence
    return;
  }
  const data = await readAll(request);
  received += data.length;
  //@ The client sends a fingerprint along. A damaged part is refused at once.
  if (md5(data) !== request.headers["x-md5"]) return reply(400, "damaged on the way");
  //@ The part is kept under its number. The same number again replaces it.
  parts.set(n, data);
  reply(200, md5(data));
}

async function call(method: string, path: string, body?: Uint8Array<ArrayBuffer> | string, headers: Record<string, string> = {}): Promise<{ status: number; text: string }> {
  const answer = await fetch(`http://127.0.0.1:${PORT}${path}`, { method, body, headers });
  return { status: answer.status, text: await answer.text() };
}

const server = http.createServer(store);
await once(server.listen(PORT, "127.0.0.1"), "listening");
const video = Buffer.concat(Array.from({ length: 22 * MB / 32 }, (_, i) => createHash("sha256").update(String(i)).digest()));
console.log(`the video has ${video.length / MB} MB`);
const { text: upload } = await call("POST", "/video.mp4?uploads");
const tags: Tag[] = [];
for (let n = 1; (n - 1) * PART < video.length; n++) {
  const piece = video.subarray((n - 1) * PART, n * PART);
  //@ Only this one part is tried again.
  for (const attempt of [1, 2, 3]) {
    try {
      const { status, text: tag } = await call("PUT", `/video.mp4?partNumber=${n}&uploadId=${upload}`, piece, { "X-MD5": md5(piece) });
      console.log(`  part ${n}, ${piece.length / MB} MB, attempt ${attempt}: ${status}`);
      tags.push([n, tag]);
      break;
    } catch {
      console.log(`  part ${n}, attempt ${attempt}: the connection broke`);
    }
  }
}
console.log("before the last step:", (await call("GET", "/video.mp4")).status);
const done = await call("POST", `/video.mp4?uploadId=${upload}`, JSON.stringify(tags));
console.log("complete:", done.status, " after it:", (await call("GET", "/video.mp4")).status);
console.log("same content:", done.text === sha256(video));
console.log(`sent ${(received / MB).toFixed(1)} MB for a file of ${video.length / MB} MB`);
server.close();
server.closeAllConnections();
