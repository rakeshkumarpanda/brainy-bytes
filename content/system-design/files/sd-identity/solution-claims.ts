// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Assignment: Ask the questions in the right order. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-claims.ts (Node.js 22.18 or newer).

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

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("decide({ alg: \"RS256\", sealOk: true, iss: \"L\", aud: \"orders\", exp: 100, sub: \"asha\" }, { L: \"RS256\", me: \"orders\" }, 50)", "\"ok asha\"", () => decide({ alg: "RS256", sealOk: true, iss: "L", aud: "orders", exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50));
  await bbCheck("decide({ alg: \"none\", sealOk: false, iss: \"L\", aud: \"orders\", exp: 100, sub: \"asha\" }, { L: \"RS256\", me: \"orders\" }, 50)", "\"method\"", () => decide({ alg: "none", sealOk: false, iss: "L", aud: "orders", exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50));
  await bbCheck("decide({ alg: \"RS256\", sealOk: true, iss: \"L\", aud: [\"photos\", \"mail\"], exp: 100, sub: \"asha\" }, { L: \"RS256\", me: \"orders\" }, 50)", "\"audience\"", () => decide({ alg: "RS256", sealOk: true, iss: "L", aud: ["photos", "mail"], exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50));
  await bbCheck("decide({ alg: \"RS256\", sealOk: true, iss: \"L\", aud: \"my-orders\", exp: 100, sub: \"asha\" }, { L: \"RS256\", me: \"orders\" }, 50)", "\"audience\"", () => decide({ alg: "RS256", sealOk: true, iss: "L", aud: "my-orders", exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50));
  await bbCheck("decide({ alg: \"RS256\", sealOk: true, iss: \"L\", aud: [\"orders\"], exp: 100, sub: \"asha\" }, { L: \"RS256\", me: \"orders\" }, 129)", "\"ok asha\"", () => decide({ alg: "RS256", sealOk: true, iss: "L", aud: ["orders"], exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 129));
  await bbCheck("decide({ alg: \"RS256\", sealOk: true, iss: \"L\", aud: [\"orders\"], sub: \"asha\" }, { L: \"RS256\", me: \"orders\" }, 5)", "\"expired\"", () => decide({ alg: "RS256", sealOk: true, iss: "L", aud: ["orders"], sub: "asha" }, { L: "RS256", me: "orders" }, 5));
  await bbCheck("decide({ alg: \"orders\", sealOk: true, iss: \"me\", aud: \"orders\", exp: 100, sub: \"asha\" }, { L: \"RS256\", me: \"orders\" }, 50)", "\"issuer\"", () => decide({ alg: "orders", sealOk: true, iss: "me", aud: "orders", exp: 100, sub: "asha" }, { L: "RS256", me: "orders" }, 50));
}
bbMain();
