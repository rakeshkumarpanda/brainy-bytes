function decide(personMfa, device, app) {
  if (!personMfa) return "deny: sign in again";
  if (app === "admin-portal") return device === "paw" ? "allow" : "deny: admin only from a privileged workstation";
  if (device === "managed" || device === "paw") return "allow";
  if (device === "personal") return app !== "payroll" ? "allow in browser, no downloads" : "deny: payroll needs a managed device";
  return "deny: unknown device";
}

for (const [mfa, dev, app] of [[true, "managed", "mail"], [true, "personal", "mail"], [true, "personal", "payroll"], [true, "managed", "admin-portal"], [true, "paw", "admin-portal"]]) {
  console.log(`${dev.padEnd(8)} ${app.padEnd(12)} -> ${decide(mfa, dev, app)}`);
}
