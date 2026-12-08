const hr = new Set<string>(["ana", "ben", "dev"]); // people employed today
const apps: Record<string, Set<string>> = {
  payroll: new Set(["ana", "cara"]),
  lms: new Set(["ana", "ben", "dev", "eve"]),
  cloud: new Set(["ben", "svc-backup"]),
};
const serviceAccounts = new Set<string>(["svc-backup"]); // owned machine identities, reviewed separately

for (const app of Object.keys(apps).sort()) {
  const orphans = [...apps[app]].filter(a => !hr.has(a) && !serviceAccounts.has(a)).sort();
  const shown = orphans.length ? "[" + orphans.map(o => `'${o}'`).join(", ") + "]" : "none";
  console.log(`${app.padEnd(8)} orphans: ${shown}`);
}
