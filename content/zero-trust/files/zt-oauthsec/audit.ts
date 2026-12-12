type Rule = [string, boolean, string];
const RULES: Rule[] = [
  ["pkce_required", true, "PKCE required for all clients"],
  ["implicit_enabled", false, "Implicit grant disabled"],
  ["password_grant_enabled", false, "Password grant disabled"],
  ["exact_redirects", true, "Exact redirect URI matching"],
  ["refresh_rotation", true, "Refresh token rotation"],
];

function audit(cfg: Record<string, boolean>): number {
  let passed = 0;
  for (const [key, want, text] of RULES) {
    const ok = cfg[key] === want;
    if (ok) passed += 1;
    console.log((ok ? "PASS " : "FAIL ") + text);
  }
  return passed;
}

const cfg: Record<string, boolean> = { pkce_required: true, implicit_enabled: true, password_grant_enabled: false, exact_redirects: false, refresh_rotation: true };
console.log("score:", audit(cfg), "of", RULES.length);
