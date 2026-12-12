interface Token { scope: string; exp: number }

function check(token: Token, now: number, needed: string): string {
  if (now >= token.exp) return "401 expired: use the refresh token";
  if (!token.scope.split(" ").includes(needed)) return "403 insufficient_scope";
  return "200 ok";
}

const token: Token = { scope: "photos.read profile", exp: 1000 };
const cases: [number, string][] = [[400, "photos.read"], [400, "photos.write"], [1200, "photos.read"]];
for (const [now, needed] of cases) {
  console.log(`t=${String(now).padEnd(5)} ${needed.padEnd(13)} -> ${check(token, now, needed)}`);
}
