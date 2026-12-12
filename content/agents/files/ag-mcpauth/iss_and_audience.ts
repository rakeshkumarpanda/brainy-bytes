// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx iss_and_audience.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Two checks from the MCP spec: the client checks iss before using a code, the server checks aud on every token.
type Redirect = { code: string; state: string; iss?: string };
type Token = { iss: string; aud: string; scope: string };

function clientAcceptsRedirect(r: Redirect, sentState: string, recordedIssuer: string): string {
  if (r.state !== sentState) return "reject: state does not match (possible CSRF)";
  if (r.iss !== undefined && r.iss !== recordedIssuer) return "reject: iss mismatch (possible mix-up attack)";
  return "ok: redeem the code at the token endpoint";
}

function serverAcceptsToken(t: Token, me: string): string {
  return t.aud === me ? "ok" : `reject: audience is ${t.aud}, not this server`;
}

const issuer = "https://auth.library.example";
console.log(clientAcceptsRedirect({ code: "abc", state: "s1", iss: issuer }, "s1", issuer));
console.log(clientAcceptsRedirect({ code: "abc", state: "s1", iss: "https://evil.example" }, "s1", issuer));
console.log(serverAcceptsToken({ iss: issuer, aud: "https://mail.example/api", scope: "read" }, "https://mcp.library.example/mcp"));
