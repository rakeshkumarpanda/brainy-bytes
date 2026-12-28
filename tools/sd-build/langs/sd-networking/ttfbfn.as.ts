//== starter
function ttfb(stack: string, rtt: number, serverMs: number): number {
  // your code here
  return 0;
}
//== solution
function ttfb(stack: string, rtt: number, serverMs: number): number {
  const handshake: Record<string, number> = { tls12: 3, tls13: 2, quic: 1, "0rtt": 0 };
  return (handshake[stack] + 1) * rtt + serverMs;
}
//== tests
ttfb("tls12", 100, 20)
ttfb("tls13", 80, 20)
ttfb("quic", 50, 0)
ttfb("0rtt", 80, 20)
