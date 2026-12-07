type Claims = { sub: string; email: string; roles: string[]; exp: number };
const claims: Claims = { sub: "user-1842", email: "ana@school.example", roles: ["student"], exp: 1767225600 };
for (const [name, value] of Object.entries(claims)) {
  const shown = Array.isArray(value) ? "['" + value.join("', '") + "']" : String(value);
  console.log(name.padEnd(6) + " -> " + shown);
}
console.log("is a teacher?", claims.roles.includes("teacher") ? "True" : "False");
