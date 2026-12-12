const enc = new TextEncoder();
const b64url = bytes => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function seal(key, msg) {
  const k = await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(msg))));
}

async function main() {
  const key = "school-shared-secret-2026";
  const tag = await seal(key, "user=ana&role=student");
  console.log("seal:", tag);
  for (const m of ["user=ana&role=student", "user=ana&role=teacher"]) {
    const ok = (await seal(key, m)) === tag;
    console.log(m, "->", ok ? "valid" : "CHANGED");
  }
}
main();
