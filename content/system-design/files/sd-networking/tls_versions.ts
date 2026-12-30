// 1.2 Networking that changes designs
// Program "tls_versions" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node tls_versions.ts (Node.js 22.18 or newer).

// TLS 1.2 against TLS 1.3 through a relay that adds 25 ms each way, so one round trip is 50 ms.
import { execFileSync } from "node:child_process";
import { once } from "node:events";
import { mkdtempSync, readFileSync } from "node:fs";
import net from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import tls from "node:tls";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
const ONE_WAY = 25;

// 1. a throwaway certificate for localhost, made with the openssl command
const dir = mkdtempSync(join(tmpdir(), "tls-"));
const certFile = join(dir, "cert.pem"), keyFile = join(dir, "key.pem");
execFileSync("openssl", ["req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
  "-nodes", "-keyout", keyFile, "-out", certFile, "-days", "1", "-subj", "/CN=localhost",
  "-addext", "subjectAltName=DNS:localhost"], { stdio: "ignore" });
const cert = readFileSync(certFile), key = readFileSync(keyFile);

// 2. a tiny HTTPS server
const backend = tls.createServer({ cert, key }, socket => {
  socket.once("data", () => socket.end("HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"));
});

// 3. the relay: every chunk is delivered ONE_WAY ms after it was read, like a long cable
function pipe(from: net.Socket, to: net.Socket): void {
  from.on("data", chunk => setTimeout(() => to.write(chunk), ONE_WAY));
  from.on("end", () => setTimeout(() => to.end(), ONE_WAY));
}
const relay = net.createServer(client => {
  const server = net.connect(PORT + 1, "127.0.0.1");
  pipe(client, server);
  pipe(server, client);
});

await once(backend.listen(PORT + 1, "127.0.0.1"), "listening");
await once(relay.listen(PORT, "127.0.0.1"), "listening");

// 4. the client: the same request with TLS 1.2 and with TLS 1.3
const rtt = 2 * ONE_WAY;
console.log(`one round trip through the relay: ${rtt} ms`);
for (const maxVersion of ["TLSv1.2", "TLSv1.3"] as const) {
  const raw = net.connect(PORT, "127.0.0.1");
  await once(raw, "connect");
  const t0 = performance.now();
  const socket = tls.connect({ socket: raw, servername: "localhost", ca: cert, maxVersion });
  await once(socket, "secureConnect");
  const t1 = performance.now();
  socket.write("GET / HTTP/1.1\r\nHost: localhost\r\n\r\n");
  const [data] = await once(socket, "data");
  const t2 = performance.now();
  const first = data.toString().split("\r\n")[0];
  const handshake = (t1 - t0).toFixed(0).padStart(4), request = (t2 - t1).toFixed(0).padStart(3);
  console.log(`${socket.getProtocol()}: handshake ${handshake} ms = ${((t1 - t0) / rtt).toFixed(1)} round trips, ` +
    `request ${request} ms, got '${first}', cipher ${socket.getCipher().name}`);
  socket.end();
}
relay.close();
backend.close();
