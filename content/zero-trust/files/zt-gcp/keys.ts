interface SA { email: string; user_keys: number; roles: string[] }
const accounts: SA[] = [
  { email: "web@grades.iam.gserviceaccount.com", user_keys: 0, roles: ["roles/storage.objectViewer"] },
  { email: "123-compute@developer.gserviceaccount.com", user_keys: 0, roles: ["roles/editor"] },
  { email: "etl@grades.iam.gserviceaccount.com", user_keys: 2, roles: ["roles/bigquery.dataEditor"] },
];
const BASIC = new Set<string>(["roles/owner", "roles/editor", "roles/viewer"]);

for (const a of accounts) {
  const issues: string[] = [];
  if (a.user_keys) issues.push(`${a.user_keys} user managed keys`);
  if (a.roles.some(r => BASIC.has(r))) issues.push("basic role");
  if (a.email.endsWith("-compute@developer.gserviceaccount.com")) issues.push("default compute account in use");
  console.log(a.email.split("@")[0], "->", issues.length ? issues.join("; ") : "ok");
}
