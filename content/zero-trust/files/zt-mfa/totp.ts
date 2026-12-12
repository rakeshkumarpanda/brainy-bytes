async function totp(secret: string, unixTime: number, digits = 8, step = 30): Promise<string> {
  const counter = new Uint8Array(8);
  let c = Math.floor(unixTime / step);
  for (let i = 7; i >= 0; i--) { counter[i] = c % 256; c = Math.floor(c / 256); }
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-1" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, counter));
  const offset = mac[mac.length - 1] & 0x0f;
  const number = ((mac[offset] & 0x7f) * 2 ** 24) + (mac[offset + 1] << 16) + (mac[offset + 2] << 8) + mac[offset + 3];
  return String(number % 10 ** digits).padStart(digits, "0");
}

async function main(): Promise<void> {
  const secret = "12345678901234567890";
  for (const t of [59, 1111111109, 1234567890, 2000000000]) console.log(t, await totp(secret, t));
  console.log("6 digit code at 59:", await totp(secret, 59, 6));
}
main();
