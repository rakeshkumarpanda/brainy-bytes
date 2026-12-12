type Request = { name: string; userOk: boolean; deviceHealthy: boolean; sensitivity: "low" | "high"; phishingResistantMfa: boolean; risk: number };
type Decision = "allow" | "step up" | "deny";

function decide(req: Request): Decision {
  if (!req.userOk) return "deny";
  if (!req.deviceHealthy) return "deny";
  if (req.sensitivity === "high" && !req.phishingResistantMfa) return "step up";
  if (req.risk > 70) return "step up";
  return "allow";
}

const requests: Request[] = [
  { name: "Ana, managed laptop, payroll, passkey", userOk: true, deviceHealthy: true, sensitivity: "high", phishingResistantMfa: true, risk: 10 },
  { name: "Ana, old phone without updates", userOk: true, deviceHealthy: false, sensitivity: "low", phishingResistantMfa: true, risk: 10 },
  { name: "Ben, payroll with SMS code only", userOk: true, deviceHealthy: true, sensitivity: "high", phishingResistantMfa: false, risk: 20 },
  { name: "Ben, wiki, new country at 3 am", userOk: true, deviceHealthy: true, sensitivity: "low", phishingResistantMfa: false, risk: 85 },
];
for (const r of requests) console.log(decide(r).padEnd(8) + " " + r.name);
