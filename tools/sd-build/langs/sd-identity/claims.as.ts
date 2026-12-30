//== starter
type Token = { alg?: string; sealOk?: boolean; iss?: string; aud?: string | string[]; exp?: number; sub?: string };

function decide(token: Token, rules: Record<string, string>, now: number): string {
  // your code here
  return "";
}
//== solution
type Token = { alg?: string; sealOk?: boolean; iss?: string; aud?: string | string[]; exp?: number; sub?: string };

function decide(token: Token, rules: Record<string, string>, now: number): string {
  const issuer = token.iss;
  if (issuer === undefined || issuer === "me" || !Object.hasOwn(rules, issuer)) return "issuer";
  if (token.alg !== rules[issuer]) return "method";
  if (token.sealOk !== true) return "seal";
  const audience = Array.isArray(token.aud) ? token.aud : [token.aud];      // one text becomes a list
  if (!audience.includes(rules.me)) return "audience";
  if (token.exp === undefined || now >= token.exp + 30) return "expired";
  return "ok " + token.sub;
}
//== tests
decide({ alg: "RS256", sealOk: true, iss: "L", aud: "orders", exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50)
decide({ alg: "none", sealOk: false, iss: "L", aud: "orders", exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50)
decide({ alg: "RS256", sealOk: true, iss: "L", aud: ["photos", "mail"], exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50)
decide({ alg: "RS256", sealOk: true, iss: "L", aud: "my-orders", exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50)
decide({ alg: "RS256", sealOk: true, iss: "L", aud: ["orders"], exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 129)
decide({ alg: "RS256", sealOk: true, iss: "L", aud: ["orders"], sub: "asha" }, { L: "RS256", me: "orders" }, 5)
decide({ alg: "orders", sealOk: true, iss: "me", aud: "orders", exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50)
