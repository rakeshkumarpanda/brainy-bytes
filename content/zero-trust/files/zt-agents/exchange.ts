type Token = { sub: string; scope: string };
const userToken: Token = { sub: "ana", scope: "calendar:read calendar:write mail:send files:read" };
const agentAllowed = new Set<string>(["calendar:read", "mail:draft", "files:read"]);
const asked = new Set<string>(["calendar:read", "mail:send", "files:read"]);
const userScopes = new Set<string>(userToken.scope.split(" "));

const granted: string[] = [...asked].filter(s => agentAllowed.has(s) && userScopes.has(s)).sort();
const newToken: Record<string, string | number | { sub: string }> = {
  sub: userToken.sub,                    // the person
  act: { sub: "agent:week-planner" },    // who is really acting
  aud: "https://mcp.school.example",     // one server only
  scope: granted.join(" "),
  expires_in: 300,
};
for (const [k, v] of Object.entries(newToken)) {
  const shown = typeof v === "object" ? `{'sub': '${v.sub}'}` : v;
  console.log(k.padEnd(10), shown);
}
const dropped: string[] = [...asked].filter(s => !granted.includes(s)).sort();
console.log("dropped   ", "[" + dropped.map(s => `'${s}'`).join(", ") + "]");
