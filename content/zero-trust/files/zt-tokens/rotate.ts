interface Family { active: string; used: Set<string>; revoked: boolean }
const family: Family = { active: "rt-1", used: new Set<string>(), revoked: false };

function refresh(rt: string): string {
  if (family.revoked) return "family revoked: sign in again";
  if (family.used.has(rt)) {
    family.revoked = true;
    return "REUSE of " + rt + ": revoke everything";
  }
  if (rt !== family.active) return "unknown token";
  family.used.add(rt);
  const n = Number(rt.split("-")[1]) + 1;
  family.active = `rt-${n}`;
  return "ok, new refresh token " + family.active;
}

console.log("app  :", refresh("rt-1"));
console.log("app  :", refresh("rt-2"));
console.log("thief:", refresh("rt-2"));
console.log("app  :", refresh("rt-3"));
