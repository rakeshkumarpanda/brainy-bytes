//== starter
function encode(numbers: number[]): Uint8Array {
  // your code here
  return new Uint8Array();
}

function decode(data: Uint8Array): number[] {
  // your code here. Throw an Error if the data ends inside a number
  return [];
}

// writes the bytes as text for the tests
const hex = (data: Uint8Array) => [...data].map((byte) => byte.toString(16).padStart(2, "0")).join("");

function safe(data: Uint8Array): number[] | string {
  try {
    return decode(data);
  } catch {
    return "broken";
  }
}
//== solution
function encode(numbers: number[]): Uint8Array {
  const out: number[] = [];
  for (let n of numbers) {
    while (n > 127) {
      out.push(n & 127 | 128);
      n >>= 7;
    }
    out.push(n);
  }
  return Uint8Array.from(out);
}

function decode(data: Uint8Array): number[] {
  const numbers: number[] = [];
  let n = 0;
  let shift = 0;
  for (const byte of data) {
    n |= (byte & 127) << shift;
    if (byte > 127) {
      shift += 7;
    } else {
      numbers.push(n);
      n = shift = 0;
    }
  }
  if (shift > 0) throw new Error("the data ends inside a number");
  return numbers;
}

// writes the bytes as text for the tests
const hex = (data: Uint8Array) => [...data].map((byte) => byte.toString(16).padStart(2, "0")).join("");

function safe(data: Uint8Array): number[] | string {
  try {
    return decode(data);
  } catch {
    return "broken";
  }
}
//== tests
hex(encode([150]))
hex(encode([0, 127, 128]))
decode(encode([5, 300, 2_000_000, 0]))
safe(Uint8Array.of(0x96))
decode(new Uint8Array())
