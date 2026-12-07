// From the Brainy Bytes AI Agents and Agentic Workflows subject.
// Run it with: npx tsx get_by_role.ts   (or compile with tsc and run the .js with node)
// It runs offline. Every model in it is a small scripted stand in, so no API key is needed.

// Find elements by role and name, the way browser test tools read the accessibility tree.
type El = { role: "button" | "link" | "textbox"; name: string };
const screenEls: El[] = [
  { role: "textbox", name: "Search products" },
  { role: "button", name: "Search" },
  { role: "link", name: "Steel water bottle, 1 litre" },
  { role: "button", name: "Add to cart" },
  { role: "button", name: "Buy now" },
];

function getByRole(role: El["role"], name: string): El {
  const hits = screenEls.filter((e) => e.role === role && e.name.toLowerCase().includes(name.toLowerCase()));
  if (hits.length !== 1) throw new Error(`expected 1 ${role} named "${name}", found ${hits.length}`);
  return hits[0];
}

console.log(getByRole("textbox", "search").name);
console.log(getByRole("button", "add to cart").name);
try { getByRole("button", "o"); } catch (e) { console.log((e as Error).message); }
