interface Claims { iss: string; sub: string; email?: string }
const accounts = new Map<string, { email?: string }>();

function signIn(claims: Claims): string {
  const key = claims.iss + "|" + claims.sub; // stable, unique per provider
  if (!accounts.has(key)) {
    accounts.set(key, { email: claims.email });
    return "new account " + key;
  }
  return "existing account " + key;
}

console.log(signIn({ iss: "https://id.example", sub: "1001", email: "ana@school.example" }));
console.log(signIn({ iss: "https://id.example", sub: "1001", email: "ana.new@school.example" }));
console.log(signIn({ iss: "https://other-idp.example", sub: "77", email: "ana@school.example" }));
console.log("accounts:", accounts.size);
