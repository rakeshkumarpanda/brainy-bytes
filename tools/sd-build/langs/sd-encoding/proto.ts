//@note The bytes are plain arrays of numbers, and TextEncoder and TextDecoder turn texts into bytes and back. A real project lets a compiler such as protoc write the code for its messages.
//@varies The unknown bytes are printed as hexadecimal numbers here, and Python prints them as text. 22 is the tag of field 4, 04 is the length, and the last four bytes are the letters of Pune.
// The wire format of Protocol Buffers by hand: numbers and texts, each with a tag in front.
type Message = Record<string, number | string>;
type Schema = Record<string, number>;              // name -> field number

const hex = (bytes: number[]) => bytes.map((byte) => byte.toString(16).padStart(2, "0")).join(" ");

function varint(n: number): number[] {
  const out: number[] = [];
  while (n > 127) {
    out.push(n & 127 | 128);                       // seven bits, and the top bit says: more follows
    n >>= 7;
  }
  return [...out, n];
}

function readVarint(data: number[], at: number): [value: number, after: number] {
  let n = 0, shift = 0;
  while (true) {
    const byte = data[at++];
    n |= (byte & 127) << shift;
    shift += 7;
    if (byte < 128) return [n, at];
  }
}

function encode(message: Message, schema: Schema): number[] {
  const out: number[] = [];
  for (const [name, value] of Object.entries(message)) {
    if (typeof value === "number") {
      out.push(...varint(schema[name] << 3 | 0), ...varint(value));
    } else {
      const raw = new TextEncoder().encode(value);
      out.push(...varint(schema[name] << 3 | 2), ...varint(raw.length), ...raw);
    }
  }
  return out;
}

function decode(data: number[], schema: Schema): { message: Message; unknown: number[] } {
  const names = new Map(Object.entries(schema).map(([name, number]) => [number, name]));
  const message: Message = {}, unknown: number[] = [];
  let at = 0;
  while (at < data.length) {
    const start = at;
    let tag: number, value: number | string;
    [tag, at] = readVarint(data, at);
    const number = tag >> 3, kind = tag & 7;
    [value, at] = readVarint(data, at);
    if (kind === 2) {                              // the number was a length, the text follows
      const end = at + value;
      value = new TextDecoder().decode(new Uint8Array(data.slice(at, end)));
      at = end;
    }
    const name = names.get(number);
    if (name) message[name] = value;
    else unknown.push(...data.slice(start, at));   // not in my schema: keep the bytes as they are
  }
  return { message, unknown };
}

const show = (message: Message) => JSON.stringify(message);

console.log("150 as a varint:", hex(varint(150)));
const oldSchema = { id: 1, name: 2 };
const newSchema = { id: 1, full_name: 2, city: 4 };            // renamed field 2, new field 4
const data = encode({ id: 150, full_name: "Asha", city: "Pune" }, newSchema);
console.log(data.length, "bytes:", hex(data));
const { message, unknown } = decode(data, oldSchema);
console.log("old program sees", show(message), "and keeps", hex(unknown));
const again = [...encode(message, oldSchema), ...unknown];
console.log("passed on, the new program reads", show(decode(again, newSchema).message));
console.log("new program reads old data:", show(decode(encode({ id: 7, name: "Bilal" }, oldSchema), newSchema).message));
const wrong = { id: 1, phone: 2 };                             // somebody gives number 2 to another field
console.log("number 2 used again:", show(decode(data, wrong).message));
