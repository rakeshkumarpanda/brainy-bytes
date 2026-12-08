interface User { dept: string; roles: string[] }
interface Res { dept: string; label: string; amount: number }
interface Ctx { device_managed: boolean }

function decide(user: User, action: string, resource: Res, ctx: Ctx): string {
  if (!ctx.device_managed) return "deny: unmanaged device";
  if (action === "read" && user.dept === resource.dept) return "permit: same department";
  if (action === "read" && resource.label === "public") return "permit: public";
  if (action === "approve" && user.roles.includes("manager") && resource.amount <= 5000) return "permit: manager under limit";
  return "deny: no rule matched";
}

const ana: User = { dept: "finance", roles: ["manager"] };
const cases: [string, Res, Ctx][] = [
  ["read", { dept: "finance", label: "internal", amount: 0 }, { device_managed: true }],
  ["read", { dept: "hr", label: "internal", amount: 0 }, { device_managed: true }],
  ["approve", { dept: "finance", label: "internal", amount: 9000 }, { device_managed: true }],
  ["read", { dept: "finance", label: "internal", amount: 0 }, { device_managed: false }],
];
for (const [action, res, ctx] of cases) {
  console.log(action, res.dept, "->", decide(ana, action, res, ctx));
}
