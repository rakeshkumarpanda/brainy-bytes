//@note A socket of Node.js delivers pieces of any size, so the small class Line collects them until enough bytes are there. In a browser the client is new WebSocket(address), and in a project the server is the package ws.
// A WebSocket by hand: the handshake, one frame in each direction, a ping and a polite goodbye.
import { createHash, randomBytes } from "node:crypto";
import { once } from "node:events";
import net from "node:net";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
//@ Any server in the world uses this same text.
const MAGIC = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11";                  // a constant from RFC 6455
const TEXT = 1, CLOSE = 8, PING = 9, PONG = 10;

const accept = (key: string) => createHash("sha1").update(key + MAGIC).digest("base64");

function frame(kind: number, data: Buffer, mask?: Buffer): Buffer {
  const size = data.length;
  const first = 0x80 | kind;                                           // 0x80: this frame is the whole message
  const bit = mask ? 0x80 : 0;
  let head: Buffer;
  if (size < 126) {
    head = Buffer.from([first, bit | size]);
  } else if (size < 65536) {
    head = Buffer.from([first, bit | 126, 0, 0]);
    head.writeUInt16BE(size, 2);
  } else {
    head = Buffer.from([first, bit | 127, 0, 0, 0, 0, 0, 0, 0, 0]);
    head.writeBigUInt64BE(BigInt(size), 2);
  }
  if (!mask) return Buffer.concat([head, data]);
  return Buffer.concat([head, mask, data.map((byte, i) => byte ^ mask[i % 4])]);
}

type Frame = { kind: number; data: Buffer; masked: boolean };

/** One connection. It collects what arrives, so that we can ask for an exact number of bytes. */
class Line {
  readonly socket: net.Socket;
  private store: Buffer = Buffer.alloc(0);

  constructor(socket: net.Socket) {
    this.socket = socket;
    socket.on("data", (piece) => {
      this.store = Buffer.concat([this.store, piece as Buffer]);
      socket.emit("more");
    });
  }

  async read(size: number): Promise<Buffer> {
    while (this.store.length < size) await once(this.socket, "more");
    const bytes = this.store.subarray(0, size);
    this.store = this.store.subarray(size);
    return bytes;
  }

  async readHead(): Promise<string> {                                  // everything up to the empty line
    while (!this.store.includes("\r\n\r\n")) await once(this.socket, "more");
    return (await this.read(this.store.indexOf("\r\n\r\n") + 4)).toString();
  }

  async readFrame(): Promise<Frame> {
    const [a, b] = await this.read(2);
    let size = b & 127;
    if (size === 126) size = (await this.read(2)).readUInt16BE();
    else if (size === 127) size = Number((await this.read(8)).readBigUInt64BE());
    const masked = (b & 0x80) !== 0;
    const mask = masked ? await this.read(4) : Buffer.alloc(4);
    const data = await this.read(size);
    return { kind: a & 15, data: Buffer.from(data.map((byte, i) => byte ^ mask[i % 4])), masked };
  }
}

async function serve(socket: net.Socket): Promise<void> {
  const line = new Line(socket);
  const lines = (await line.readHead()).split("\r\n").slice(1);
  const headers = new Map(lines.filter(Boolean).map((text) => text.split(": ") as [string, string]));
  //@ The browser writes here which page has opened the line. A page cannot fake it.
  if (headers.get("Origin") !== "https://shop.example") {              // a browser says which page wants to connect
    socket.end("HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n");
    return;
  }
  //@ From the next byte on, this connection no longer speaks HTTP.
  socket.write("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n" +
    `Sec-WebSocket-Accept: ${accept(headers.get("Sec-WebSocket-Key") ?? "")}\r\n\r\n`);
  while (true) {
    const { kind, data, masked } = await line.readFrame();
    if (kind === TEXT) {
      console.log(`server got '${data}', masked: ${masked}`);
      socket.write(frame(TEXT, Buffer.from(`You said ${data}`)));
      //@ The server speaks without having been asked.
      socket.write(frame(PING, Buffer.from("42")));                    // nobody asked, the server just speaks
    } else if (kind === PONG) {
      console.log("server got a pong with", data.toString());
    } else if (kind === CLOSE) {
      //@ A polite end: the other side answers the close frame, and then the line goes down.
      socket.end(frame(CLOSE, data));
      return;
    }
  }
}

async function hello(origin: string): Promise<Line> {
  const line = new Line(net.connect(PORT, "127.0.0.1"));
  const key = "dGhlIHNhbXBsZSBub25jZQ==";                              // random in real life, here the example of the RFC
  line.socket.write("GET /chat HTTP/1.1\r\nHost: shop.example\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n" +
    `Sec-WebSocket-Key: ${key}\r\nSec-WebSocket-Version: 13\r\nOrigin: ${origin}\r\n\r\n`);
  const lines = (await line.readHead()).split("\r\n");
  console.log(lines[0], "|", lines.find((text) => text.includes("Accept")) ?? "");
  return line;
}

const server = net.createServer((socket) => void serve(socket));
await once(server.listen(PORT, "127.0.0.1"), "listening");
(await hello("https://evil.example")).socket.destroy();
const line = await hello("https://shop.example");
const raw = frame(TEXT, Buffer.from("Hi"), Buffer.from([0x37, 0xfa, 0x21, 0x3d]));
console.log("client sends the bytes", raw.toString("hex").replace(/..(?=.)/g, "$& "));
line.socket.write(raw);
const reply = await line.readFrame();
console.log(`client gets (${reply.kind}, '${reply.data}')`);
const ping = await line.readFrame();
console.log("client gets a ping with", ping.data.toString());
//@ Real clients take four new random bytes for every frame.
line.socket.write(frame(PONG, ping.data, randomBytes(4)));
line.socket.write(frame(CLOSE, Buffer.from([1000 >> 8, 1000 & 255]), randomBytes(4)));
const end = await line.readFrame();
console.log("client gets a close with code", end.data.readUInt16BE());
console.log("overhead of a frame with 100 bytes from the server:", frame(TEXT, Buffer.alloc(100)).length - 100, "bytes");
server.close();
