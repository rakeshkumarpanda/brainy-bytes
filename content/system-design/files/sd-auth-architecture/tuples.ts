// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "tuples" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node tuples.ts (Node.js 22.18 or newer).

// Relations as facts, in the style of Zanzibar. Who can see a document?
type Fact = [thing: string, relation: string, who: string];

let facts: Fact[] = [
  ["doc:diary", "owner", "asha"],
  ["doc:plan", "owner", "ben"],
  ["doc:plan", "parent", "folder:tea"],
  ["folder:tea", "viewer", "group:team#member"],
  ["group:leads", "member", "carl"],
  ["group:team", "member", "asha"],
  ["group:team", "member", "group:leads#member"],
];
// rules: an owner is an editor, an editor is a viewer, and who can view the folder can view its documents
const stronger = new Map([["viewer", "editor"], ["editor", "owner"]]);
let asked = 0;

/** Return the chain of facts that gives this person the relation, or null. */
function check(thing: string, relation: string, person: string, path: string[] = []): string[] | null {
  asked++;
  if (path.length > 8) return null;                             // groups may contain each other, so stop somewhere
  for (const [t, r, who] of facts) {
    if (t !== thing || r !== relation) continue;
    const step = [...path, `${t} ${r} ${who}`];
    if (who === person) return step;
    if (who.includes("#")) {                                    // a whole group: ask whether the person is in it
      const [group, role] = who.split("#");
      const found = check(group, role, person, step);
      if (found) return found;
    }
  }
  const better = stronger.get(relation);
  if (better) {
    const found = check(thing, better, person, path);
    if (found) return found;
  }
  if (relation === "viewer") {
    const parent = facts.find(([t, r]) => t === thing && r === "parent");
    if (parent) return check(parent[2], "viewer", person, [...path, parent.join(" ")]);
  }
  return null;
}

for (const [thing, relation, person] of [["doc:plan", "viewer", "carl"], ["doc:plan", "viewer", "ben"], ["doc:plan", "editor", "asha"], ["doc:diary", "viewer", "carl"]]) {
  asked = 0;
  const chain = check(thing, relation, person);
  console.log(`${person} ${relation} of ${thing}:`, chain ? "yes" : "no", `(${asked} checks)`);
  for (const step of chain ?? []) console.log("     because", step);
}
facts = facts.filter(([thing, , who]) => !(thing === "group:leads" && who === "carl"));
console.log("carl leaves the leads:", check("doc:plan", "viewer", "carl") ? "yes" : "no");
