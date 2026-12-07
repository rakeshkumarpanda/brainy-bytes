function check(token, now, needed) {
  if (now >= token.exp) return "401 expired: use the refresh token";
  if (!token.scope.split(" ").includes(needed)) return "403 insufficient_scope";
  return "200 ok";
}

const token = { scope: "photos.read profile", exp: 1000 };
for (const [now, needed] of [[400, "photos.read"], [400, "photos.write"], [1200, "photos.read"]]) {
  console.log(`t=${String(now).padEnd(5)} ${needed.padEnd(13)} -> ${check(token, now, needed)}`);
}
