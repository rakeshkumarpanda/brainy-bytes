const enc = new TextEncoder();
const b64u = (bytes: Uint8Array): string => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const SECRET: Uint8Array<ArrayBuffer> = enc.encode("demo-secret-use-32-random-bytes!");

async function mac(text: string): Promise<string> {
  const key = await crypto.subtle.importKey("raw", SECRET, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64u(new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(text))));
}

async function sign(payload: Record<string, string>): Promise<string> {
  const head = b64u(enc.encode(JSON.stringify({ alg: "HS256", typ: "JWT" })));
  const body = b64u(enc.encode(JSON.stringify(payload)));
  return `${head}.${body}.${await mac(`${head}.${body}`)}`;
}

async function verify(token: string): Promise<boolean> {
  const [head, body, sig] = token.split(".");
  return sig === (await mac(`${head}.${body}`));
}

async function main(): Promise<void> {
  const t = await sign({ sub: "ana", role: "student" });
  console.log("token  :", t.slice(0, 40) + "...");
  console.log("valid  :", (await verify(t)) ? "True" : "False");
  const [head, , sig] = t.split(".");
  const fakeBody = b64u(enc.encode(JSON.stringify({ sub: "ana", role: "teacher" })));
  console.log("changed:", (await verify(`${head}.${fakeBody}.${sig}`)) ? "True" : "False");
}
main();
