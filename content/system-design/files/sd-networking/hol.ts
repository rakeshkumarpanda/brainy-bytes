// 1.2 Networking that changes designs
// Program "hol" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node hol.ts (Node.js 22.18 or newer).

// One lost packet. Packets of three files are mixed on the wire: h1 c1 j1 h2 c2 j2 ...
// Packet h1 is lost, and its second copy arrives some moments later. When can each file be read?
const delay = 10;
const wire = ["h1", "c1", "j1", "h2", "c2", "j2", "h3", "c3", "j3"];
const arrive = new Map(wire.map((packet, i) => [packet, i + 1]));
arrive.set("h1", 1 + delay);                        // lost, sent again

const latest = (packets: string[]) => Math.max(...packets.map(p => arrive.get(p)!));

function readyTcp(file: string): number {
  // TCP hands bytes over strictly in order, so a packet waits for every earlier packet
  const last = wire.findLastIndex(p => p.startsWith(file));
  return latest(wire.slice(0, last + 1));
}

function readyQuic(file: string): number {
  // QUIC keeps each stream in order on its own
  return latest(wire.filter(p => p.startsWith(file)));
}

for (const [file, name] of [["h", "HTML"], ["c", "CSS"], ["j", "JS"]]) {
  console.log(`${name.padEnd(4)} HTTP/2 over TCP ready at ${readyTcp(file)},  HTTP/3 over QUIC ready at ${readyQuic(file)}`);
}
