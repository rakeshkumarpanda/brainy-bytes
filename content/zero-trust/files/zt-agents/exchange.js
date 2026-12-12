const userToken = { sub: "ana", scope: "calendar:read calendar:write mail:send files:read" };
const agentAllowed = new Set(["calendar:read", "mail:draft", "files:read"]);
const asked = new Set(["calendar:read", "mail:send", "files:read"]);
const userScopes = new Set(userToken.scope.split(" "));

const granted = [...asked].filter(s => agentAllowed.has(s) && userScopes.has(s)).sort();
const newToken = {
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
const dropped = [...asked].filter(s => !granted.includes(s)).sort();
console.log("dropped   ", "[" + dropped.map(s => `'${s}'`).join(", ") + "]");
