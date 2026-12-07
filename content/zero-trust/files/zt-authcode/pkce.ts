async function challenge(verifier: string): Promise<string> {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  return btoa(String.fromCharCode(...d)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function main(): Promise<void> {
  const verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"; // test value from RFC 7636 appendix B
  const c = await challenge(verifier);
  console.log("code_challenge:", c);
  console.log("matches RFC 7636:", c === "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM" ? "True" : "False");
  console.log("stolen code with a guessed verifier:", (await challenge("guess")) === c ? "True" : "False");
}
main();
