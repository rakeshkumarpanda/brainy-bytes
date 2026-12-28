# 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
# Example "tuples" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Relations as facts, in the style of Zanzibar. Who can see a document?
facts = {("folder:tea", "viewer", "group:team#member"), ("group:team", "member", "asha"), ("group:team", "member", "group:leads#member"),
         ("group:leads", "member", "carl"), ("doc:plan", "parent", "folder:tea"), ("doc:plan", "owner", "ben"),
         ("doc:diary", "owner", "asha")}
# rules: an owner is an editor, an editor is a viewer, and who can view the folder can view its documents
stronger = {"viewer": ["editor"], "editor": ["owner"]}

asked = 0

def check(thing, relation, person, path=()):
    """Return the chain of facts that gives this person the relation, or None."""
    global asked
    asked += 1
    if len(path) > 8:                                         # groups may contain each other, so stop somewhere
        return None
    for t, r, who in sorted(facts):
        if t != thing or r != relation:
            continue
        step = path + (f"{t} {r} {who}",)
        if who == person:
            return step
        if "#" in who:                                        # a whole group: ask whether the person is in it
            found = check(*who.split("#"), person, step)
            if found:
                return found
    for better in stronger.get(relation, []):
        found = check(thing, better, person, path)
        if found:
            return found
    if relation == "viewer":
        for t, r, folder in sorted(facts):
            if t == thing and r == "parent":
                return check(folder, "viewer", person, path + (f"{t} parent {folder}",))
    return None

for thing, relation, person in (("doc:plan", "viewer", "carl"), ("doc:plan", "viewer", "ben"), ("doc:plan", "editor", "asha"), ("doc:diary", "viewer", "carl")):
    asked = 0
    chain = check(thing, relation, person)
    print(f"{person} {relation} of {thing}:", "yes" if chain else "no", f"({asked} checks)")
    for step in chain or ():
        print("     because", step)
facts.remove(("group:leads", "member", "carl"))
print("carl leaves the leads:", "yes" if check("doc:plan", "viewer", "carl") else "no")
