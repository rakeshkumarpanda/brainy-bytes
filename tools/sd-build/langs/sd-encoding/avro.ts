//@note A field of a schema is an object, and the name default is only there if the field has a default.
//@varies The invisible character with the number 8 is printed as \b here, and Python prints it as \x08.
// A small Avro: no names and no tags in the data. The reader needs the schema of the writer.
type Value = number | string;
type Field = { name: string; kind: "int" | "string"; default?: Value };
type Schema = Field[];
type Message = Record<string, Value>;

function number(n: number): number[] {             // zigzag, then seven bits at a time
  n = n >= 0 ? n * 2 : -n * 2 - 1;
  const out: number[] = [];
  while (n > 127) {
    out.push(n & 127 | 128);
    n >>= 7;
  }
  return [...out, n];
}

function readNumber(data: Uint8Array, at: number): [number, number] {
  let n = 0;
  let shift = 0;
  while (true) {
    const byte = data[at];
    n |= (byte & 127) << shift;
    at += 1;
    shift += 7;
    if (byte < 128) return [n % 2 === 0 ? n / 2 : -(n + 1) / 2, at];
  }
}

function write(message: Message, schema: Schema): Uint8Array {
  const out: number[] = [];
  for (const { name, kind } of schema) {           // the order of the schema is the order of the bytes
    const value = message[name];
    if (kind === "int") {
      out.push(...number(Number(value)));
    } else {
      const raw = new TextEncoder().encode(String(value));
      out.push(...number(raw.length), ...raw);
    }
  }
  return Uint8Array.from(out);
}

function read(data: Uint8Array, writer: Schema, reader: Schema): Message {
  const found: Message = {};
  let at = 0;
  for (const { name, kind } of writer) {           // walk through the bytes with the writer's schema
    const [value, next] = readNumber(data, at);
    at = next;
    if (kind === "string") {
      at += value;
      found[name] = new TextDecoder().decode(data.subarray(next, at));
    } else {
      found[name] = value;
    }
  }
  const result: Message = {};
  for (const field of reader) {                    // then answer in the shape that the reader expects
    const value = found[field.name] ?? field.default;
    if (value === undefined) throw new Error(`no value and no default for ${field.name}`);
    result[field.name] = value;
  }
  return result;
}

const hex = (data: Uint8Array) => [...data].map((byte) => byte.toString(16).padStart(2, "0")).join(" ");

console.log("spec example:", hex(write({ a: 27, b: "foo" }, [{ name: "a", kind: "int" }, { name: "b", kind: "string" }])));
const id: Field = { name: "id", kind: "int" };
const name: Field = { name: "name", kind: "string" };
const v1 = [id, name];
const v2: Schema = [id, name, { name: "city", kind: "string", default: "unknown" }];
const v3: Schema = [name, id, { name: "age", kind: "int" }];
const old = write({ id: 27, name: "Asha" }, v1);
const fresh = write({ id: 27, name: "Asha", city: "Pune" }, v2);
console.log("old data, new reader:", read(old, v1, v2));
console.log("new data, old reader:", read(fresh, v2, v1));
try {
  read(old, v1, v3);
} catch (error) {
  console.log("a new field without a default:", (error as Error).message);
}
const swapped = [name, id];
console.log("read with the wrong schema:", read(write({ id: 2, name: "Asha" }, v1), swapped, v1));
