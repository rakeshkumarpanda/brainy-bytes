const enc = new TextEncoder();
const b64 = (bytes: Uint8Array): string => btoa(String.fromCharCode(...bytes));
const hex = (s: string): Uint8Array<ArrayBuffer> => new Uint8Array((s.match(/../g) ?? []).map(x => parseInt(x, 16)));

async function pbkdf2(password: string, salt: Uint8Array<ArrayBuffer>, iterations: number): Promise<Uint8Array> {
  const key = await crypto.subtle.importKey("raw", enc.encode(password), "PBKDF2", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt, iterations }, key, 256));
}

async function main(): Promise<void> {
  const salt = hex("6a1f0c55b2e94d7ea0c3f1d26b8e7c90");
  const iterations = 600000;
  const h = await pbkdf2("correct horse battery staple", salt, iterations);
  console.log("stored:", `pbkdf2-sha256$${iterations}$${b64(salt)}$${b64(h).slice(0, 16)}...`);
  const again = await pbkdf2("correct horse battery staple", salt, iterations);
  const wrong = await pbkdf2("correct horse battery stable", salt, iterations);
  console.log("right password matches:", b64(again) === b64(h) ? "True" : "False");
  console.log("one letter off matches:", b64(wrong) === b64(h) ? "True" : "False");
}
main();
