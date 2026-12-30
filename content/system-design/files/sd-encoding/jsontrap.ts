// 3.4 Encoding and schema evolution
// Program "jsontrap" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node jsontrap.ts (Node.js 22.18 or newer).

// JSON looks harmless. Four small surprises, and what each format weighs.
const text = '{"id":9007199254740993,"price":0.1,"tags":["new","gift"],"7":"seven"}';   // from the server
console.log(text);
const again = JSON.stringify(JSON.parse(text));
console.log("same again?", again === text, "->", again);

// JavaScript keeps every number as a 64 bit float.
const browser = JSON.parse(text);
console.log("a browser reads the id as", browser.id);
console.log("sent as text it is safe:", JSON.parse('{"id": "9007199254740993"}').id);

const photo = new Uint8Array([0x89, 0x50, 0x4e, 0x47]);
console.log("bytes:", JSON.stringify({ photo }));

const reading = { sensor: 1201, at: 1766620800, celsius: 21.5 };
const asText = new TextEncoder().encode(JSON.stringify(reading));
const packed = new DataView(new ArrayBuffer(12));          // two whole numbers and a float, 4 bytes each
packed.setInt32(0, reading.sensor, true);                  // true: the lowest byte first
packed.setInt32(4, reading.at, true);
packed.setFloat32(8, reading.celsius, true);
const hex = [...new Uint8Array(packed.buffer)].map((byte) => byte.toString(16).padStart(2, "0")).join(" ");
console.log(asText.length, "bytes as JSON,", packed.byteLength, "bytes packed:", hex);
