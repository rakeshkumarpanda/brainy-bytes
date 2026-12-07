const enc = new TextEncoder();
const b64u = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const SECRET = enc.encode("demo-secret-use-32-random-bytes!");

async function mac(text) {
  const key = await crypto.subtle.importKey("raw", SECRET, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64u(new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(text))));
}

async function sign(payload) {
  const head = b64u(enc.encode(JSON.stringify({ alg: "HS256", typ: "JWT" })));
  const body = b64u(enc.encode(JSON.stringify(payload)));
  return `${head}.${body}.${await mac(`${head}.${body}`)}`;
}

async function verify(token) {
  const [head, body, sig] = token.split(".");
  return sig === (await mac(`${head}.${body}`));
}

async function main() {
  const t = await sign({ sub: "ana", role: "student" });
  console.log("token  :", t.slice(0, 40) + "...");
  console.log("valid  :", (await verify(t)) ? "True" : "False");
  const [head, , sig] = t.split(".");
  const fakeBody = b64u(enc.encode(JSON.stringify({ sub: "ana", role: "teacher" })));
  console.log("changed:", (await verify(`${head}.${fakeBody}.${sig}`)) ? "True" : "False");
}
main();
