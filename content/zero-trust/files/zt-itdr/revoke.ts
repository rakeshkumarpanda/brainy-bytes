type Tok = { kind: string; issued: number; boundToDevice: boolean };
const tokens: Tok[] = [
  { kind: "session cookie", issued: 100, boundToDevice: false },
  { kind: "refresh token", issued: 120, boundToDevice: true },
  { kind: "access token", issued: 190, boundToDevice: false },
];
const resetAt = 150;
const revokeAll: boolean = false;

for (const t of tokens) {
  let state: string;
  if (revokeAll || t.issued >= resetAt) {
    state = t.issued >= resetAt ? "valid (new or reissued)" : "revoked";
  } else {
    state = "STILL VALID: revoke it";
  }
  console.log(`${t.kind.padEnd(15)} issued ${t.issued}: ${state}`);
}
