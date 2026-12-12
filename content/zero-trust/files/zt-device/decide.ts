type Device = "managed" | "personal" | "paw" | "unknown";

function decide(personMfa: boolean, device: Device, app: string): string {
  if (!personMfa) return "deny: sign in again";
  if (app === "admin-portal") return device === "paw" ? "allow" : "deny: admin only from a privileged workstation";
  if (device === "managed" || device === "paw") return "allow";
  if (device === "personal") return app !== "payroll" ? "allow in browser, no downloads" : "deny: payroll needs a managed device";
  return "deny: unknown device";
}

const cases: [boolean, Device, string][] = [[true, "managed", "mail"], [true, "personal", "mail"], [true, "personal", "payroll"], [true, "managed", "admin-portal"], [true, "paw", "admin-portal"]];
for (const [mfa, dev, app] of cases) {
  console.log(`${dev.padEnd(8)} ${app.padEnd(12)} -> ${decide(mfa, dev, app)}`);
}
