interface Claims { iss: string; aud: string; sub: string }
interface Cond { aud: string; sub: string }

function toRegex(pattern: string): RegExp {
  return new RegExp("^" + pattern.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*") + "$");
}

function trusted(claims: Claims, cond: Cond): string {
  if (claims.iss !== "https://token.actions.githubusercontent.com") return "reject: issuer";
  if (claims.aud !== cond.aud) return "reject: audience";
  if (!toRegex(cond.sub).test(claims.sub)) return "reject: subject " + claims.sub;
  return "issue 1 hour credentials";
}

const cond: Cond = { aud: "sts.amazonaws.com", sub: "repo:school/grades:ref:refs/heads/main" };
const base = { iss: "https://token.actions.githubusercontent.com", aud: "sts.amazonaws.com" };
for (const sub of ["repo:school/grades:ref:refs/heads/main", "repo:school/grades:ref:refs/heads/test", "repo:evil/grades:ref:refs/heads/main"]) {
  console.log(sub, "->", trusted({ ...base, sub }, cond));
}
console.log("wildcard repo:*:", trusted({ ...base, sub: "repo:evil/x:ref:refs/heads/main" }, { ...cond, sub: "repo:*" }));
