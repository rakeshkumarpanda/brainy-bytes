// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx approval_request.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// An approval request a person can act on: what, why, the exact arguments, and what happens if nobody answers.
type Approval = { action: string; reason: string; args: Record<string, string | number>; expiresMin: number };
type Answer = { kind: "approve" } | { kind: "edit"; args: Record<string, string | number> } | { kind: "reject"; why: string } | { kind: "timeout" };

function render(a: Approval): string {
  const lines = Object.entries(a.args).map(([k, v]) => `  ${k}: ${v}`);
  return `${a.action}\nWhy: ${a.reason}\n${lines.join("\n")}\nNo answer in ${a.expiresMin} min means NO.`;
}

function apply(a: Approval, ans: Answer): string {
  switch (ans.kind) {
    case "approve": return `run ${a.action} as shown`;
    case "edit": return `run ${a.action} with ${JSON.stringify({ ...a.args, ...ans.args })}`;
    case "reject": return `skip ${a.action}, tell the agent: ${ans.why}`;
    case "timeout": return `skip ${a.action}: no answer, safe default is no`;
  }
}

const req: Approval = { action: "issue_refund", reason: "Item arrived broken, photo attached", args: { order: 4521, amount: 2400 }, expiresMin: 60 };
console.log(render(req));
console.log(apply(req, { kind: "edit", args: { amount: 1200 } }));
console.log(apply(req, { kind: "timeout" }));
