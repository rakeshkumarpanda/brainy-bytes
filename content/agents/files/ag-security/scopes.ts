// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx scopes.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Least privilege: each agent gets only the tools its job needs, and risky tools need a person.
type Tool = "read_order" | "search_faq" | "issue_refund" | "send_email" | "delete_account";
const RISKY: Tool[] = ["issue_refund", "send_email", "delete_account"];

const scopes: Record<string, Tool[]> = {
  faqBot: ["search_faq"],
  supportAgent: ["read_order", "search_faq", "issue_refund", "send_email"],
};

function decide(agent: string, tool: Tool): string {
  const allowed = scopes[agent] ?? [];
  if (!allowed.includes(tool)) return `DENY ${tool}: not in ${agent}'s scope`;
  if (RISKY.includes(tool)) return `ASK A PERSON before ${tool}`;
  return `ALLOW ${tool}`;
}

for (const [agent, tool] of [["faqBot", "issue_refund"], ["supportAgent", "read_order"], ["supportAgent", "issue_refund"], ["supportAgent", "delete_account"]] as [string, Tool][]) {
  console.log(decide(agent, tool));
}
