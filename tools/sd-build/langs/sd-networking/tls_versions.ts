//@note The server, the relay and the client run in one Node program without any thread. The relay holds every piece of data back with setTimeout, and all timers with the same delay end in the order in which they were started, so the data stays in order.
//@varies The TLS library of Node writes or chooses the ciphers in its own way, and the times can differ by a few ms. The number of round trips is the same.
// TLS 1.2 against TLS 1.3 through a relay that adds 25 ms each way, so one round trip is 50 ms.
import { execFileSync } from "node:child_process";
import { once } from "node:events";
import { mkdtempSync, readFileSync } from "node:fs";
import net from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import tls from "node:tls";

//@ The relay listens on PORT and passes bytes to the TLS server on PORT + 1.
const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
//@ Each direction adds 25 ms, so one round trip costs 50 ms.
const ONE_WAY = 25;

// 1. a throwaway certificate for localhost, made with the openssl command
const dir = mkdtempSync(join(tmpdir(), "tls-"));
const certFile = join(dir, "cert.pem"), keyFile = join(dir, "key.pem");
//@ A throwaway certificate for localhost, made with the openssl command.
execFileSync("openssl", ["req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
  "-nodes", "-keyout", keyFile, "-out", certFile, "-days", "1", "-subj", "/CN=localhost",
  "-addext", "subjectAltName=DNS:localhost"], { stdio: "ignore" });
const cert = readFileSync(certFile), key = readFileSync(keyFile);

// 2. a tiny HTTPS server
//@ The server side has the certificate and the key.
const backend = tls.createServer({ cert, key }, socket => {
  socket.once("data", () => socket.end("HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"));
});

// 3. the relay: every chunk is delivered ONE_WAY ms after it was read, like a long cable
function pipe(from: net.Socket, to: net.Socket): void {
  //@ Each chunk is written 25 ms after it was read, like on a long cable.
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
//@ The client caps the TLS version to compare the two.
for (const maxVersion of ["TLSv1.2", "TLSv1.3"] as const) {
  const raw = net.connect(PORT, "127.0.0.1");
  await once(raw, "connect");
  const t0 = performance.now();
  //@ The whole TLS handshake happens between this line and the event secureConnect. Its time is the handshake cost.
  const socket = tls.connect({ socket: raw, servername: "localhost", ca: cert, maxVersion });
  await once(socket, "secureConnect");
  const t1 = performance.now();
  //@ The request and the reply take one more round trip in both versions.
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
