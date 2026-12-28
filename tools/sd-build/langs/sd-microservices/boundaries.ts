//@note The checked files are the same small Python files, and a pattern finds the imports in them. For TypeScript there is a finished tool, dependency-cruiser. ESLint can do it too, with the rule no-restricted-imports.
// A guard for a modular monolith. It reads the imports and compares them with what the teams have agreed.
const program: Record<string, string> = {
  "orders/api.py":        "from catalogue.api import price\nfrom orders.rules import check",
  "orders/rules.py":      "import datetime",
  "catalogue/api.py":     "from catalogue.tables import Book",
  "catalogue/tables.py":  "import json",
  "payment/api.py":       "from orders.api import total",
  "reports/monthly.py":   "from payment.tables import Card\nfrom orders.api import total",
};
const mayUse: Record<string, string[]> = {
  orders: ["catalogue"], catalogue: [], payment: ["orders"], reports: ["orders"],
};

function imports(source: string): string[] {
  return [...source.matchAll(/^(?:from|import) ([\w.]+)/gm)].map((match) => match[1]);
}

function check(program: Record<string, string>): string[] {
  const found: string[] = [];
  for (const [path, source] of Object.entries(program)) {
    const me = path.split("/")[0];
    for (const target of imports(source)) {
      const [other, inside] = target.split(".");
      if (other === me || !(other in mayUse)) continue;      // own module, or a library
      if (inside !== "api") {
        found.push(`${path}: ${target} is private, use ${other}.api`);
      }
      if (!mayUse[me].includes(other)) {
        found.push(`${path}: ${me} may not use ${other}`);
      }
    }
  }
  return found;
}

for (const line of check(program)) console.log(line);
program["orders/rules.py"] = "from payment.api import paid";     // somebody is in a hurry
console.log("--- after the next commit");
for (const line of check(program)) console.log(line);
