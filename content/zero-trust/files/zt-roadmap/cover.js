const [admins, adminsFido] = [120, 102];
const [apps, appsSso] = [340, 221];
const [devices, managed] = [4800, 4416];

function pct(part, whole) {
  return Math.round(100 * part / whole);
}

console.log("admins with phishing resistant MFA:", pct(adminsFido, admins), "percent");
console.log("apps behind single sign on       :", pct(appsSso, apps), "percent");
console.log("devices managed and healthy      :", pct(managed, devices), "percent");
