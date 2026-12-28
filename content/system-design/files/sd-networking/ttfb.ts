// 1.2 Networking that changes designs
// Program "ttfb" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node ttfb.ts (Node.js 22.18 or newer).

// Round trips before the first byte, for four protocol stacks.
// Change rtt to your own: 10 ms in one city, 80 ms across a continent, 200 ms across the world.
const rtt = 100;            // ms
const serverMs = 20;        // time the server spends on the request

const handshakeTrips = {
  "HTTP/2, TCP + TLS 1.2": 3,      // TCP 1, TLS 1.2 2
  "HTTP/2, TCP + TLS 1.3": 2,      // TCP 1, TLS 1.3 1
  "HTTP/3, QUIC new": 1,           // transport and TLS 1.3 together
  "HTTP/3, QUIC 0-RTT": 0,         // the request rides in the first flight
};
for (const [stack, handshake] of Object.entries(handshakeTrips)) {
  const trips = handshake + 1;     // plus the request and its reply
  console.log(`${stack.padEnd(24)} ${trips} round trips -> first byte after ${trips * rtt + serverMs} ms`);
}
