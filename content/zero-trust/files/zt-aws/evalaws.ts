interface Req {
  explicit_deny: boolean; scp: boolean; rcp: boolean; identity: boolean; resource: boolean;
  boundary: boolean | null; session: boolean | null;
}

function evaluate(r: Req): string {
  if (r.explicit_deny) return "DENY: explicit deny";
  for (const layer of ["scp", "rcp"] as const) {
    if (!r[layer]) return `DENY: ${layer.toUpperCase()} does not allow`;
  }
  if (!(r.identity || r.resource)) return "DENY: no allow in identity or resource policy";
  for (const layer of ["boundary", "session"] as const) {
    if (r[layer] === false) return `DENY: ${layer} does not allow`;
  }
  return "ALLOW";
}

const base: Req = { explicit_deny: false, scp: true, rcp: true, identity: true, resource: false, boundary: null, session: null };
console.log(evaluate(base));
console.log(evaluate({ ...base, scp: false }));
console.log(evaluate({ ...base, identity: false }));
console.log(evaluate({ ...base, boundary: false }));
console.log(evaluate({ ...base, explicit_deny: true }));
