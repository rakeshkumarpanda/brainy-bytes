const enc = new TextEncoder();
const dec = new TextDecoder();
const hex = (b: Uint8Array): string => Array.from(b, x => x.toString(16).padStart(2, "0")).join("");

function xor(data: Uint8Array, key: Uint8Array): Uint8Array {
  return data.map((b, i) => b ^ key[i % key.length]);
}

const kek = enc.encode("KEK-in-the-KMS-0"); // never leaves the key service
const dek = enc.encode("data-key-1234567"); // a fresh key for this one file
const secret = enc.encode("grades: ana A, ben B");

const ciphertext = xor(secret, dek);
const wrappedDek = xor(dek, kek); // stored next to the file
console.log("stored file  :", hex(ciphertext).slice(0, 24) + "...");
console.log("stored key   :", hex(wrappedDek).slice(0, 24) + "...");

const unwrapped = xor(wrappedDek, kek); // only someone allowed to use the KEK can do this
console.log("decrypted    :", dec.decode(xor(ciphertext, unwrapped)));
console.log("KEK disabled :", "file cannot be read");
