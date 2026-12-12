async function sha256(text: string): Promise<Uint8Array> {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
}
const same = (a: Uint8Array, b: Uint8Array): boolean => a.length === b.length && a.every((v, i) => v === b[i]);

async function main(): Promise<void> {
  const authData = new Uint8Array(37);
  authData.set(await sha256("login.example"), 0);
  authData[32] = 0x1d;
  new DataView(authData.buffer).setUint32(33, 7);

  const rpHash = authData.slice(0, 32), flags = authData[32];
  const counter = new DataView(authData.buffer).getUint32(33);
  console.log("length:", authData.length, "bytes");
  console.log("rpIdHash ok:", same(rpHash, await sha256("login.example")) ? "True" : "False");
  console.log("rpIdHash for a look alike:", same(rpHash, await sha256("login-example.test")) ? "True" : "False");
  const bits: [string, number][] = [["UP", 0x01], ["UV", 0x04], ["BE", 0x08], ["BS", 0x10], ["AT", 0x40]];
  for (const [name, bit] of bits) {
    console.log(`${name}: ${flags & bit ? "yes" : "no"}`);
  }
  console.log("sign count:", counter);
}
main();
