// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "tuples" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 tuples.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Relations as facts, in the style of Zanzibar. Who can see a document?
use std::collections::BTreeSet;

type Fact = (&'static str, &'static str, &'static str);

struct Relations {
    facts: BTreeSet<Fact>,
    asked: u32,
}

// rules: an owner is an editor, an editor is a viewer, and who can view the folder can view its documents
fn stronger(relation: &str) -> Option<&'static str> {
    match relation {
        "viewer" => Some("editor"),
        "editor" => Some("owner"),
        _ => None,
    }
}

fn longer(path: &[Fact], fact: Fact) -> Vec<Fact> {
    [path, &[fact]].concat()
}

impl Relations {
    /// Return the chain of facts that gives this person the relation, or None.
    fn check(&mut self, thing: &str, relation: &str, person: &str, path: &[Fact]) -> Option<Vec<Fact>> {
        self.asked += 1;
        // groups may contain each other, so stop somewhere
        if path.len() > 8 {
            return None;
        }
        let about: Vec<Fact> = self.facts.iter().copied().filter(|fact| fact.0 == thing).collect();
        for fact in about.iter().copied().filter(|fact| fact.1 == relation) {
            let step = longer(path, fact);
            if fact.2 == person {
                return Some(step);
            }
            // a whole group: ask whether the person is in it
            if let Some((group, role)) = fact.2.split_once('#') {
                let found = self.check(group, role, person, &step);
                if found.is_some() {
                    return found;
                }
            }
        }
        let better = stronger(relation).and_then(|better| self.check(thing, better, person, path));
        better.or_else(|| {
            let parent = *about.iter().find(|fact| relation == "viewer" && fact.1 == "parent")?;
            self.check(parent.2, "viewer", person, &longer(path, parent))
        })
    }
}

fn main() {
    let facts = BTreeSet::from([
        ("folder:tea", "viewer", "group:team#member"),
        ("group:team", "member", "asha"),
        ("group:team", "member", "group:leads#member"),
        ("group:leads", "member", "carl"),
        ("doc:plan", "parent", "folder:tea"),
        ("doc:plan", "owner", "ben"),
        ("doc:diary", "owner", "asha"),
    ]);
    let mut relations = Relations { facts, asked: 0 };
    let answer = |chain: &Option<Vec<Fact>>| if chain.is_some() { "yes" } else { "no" };
    for (thing, relation, person) in [("doc:plan", "viewer", "carl"), ("doc:plan", "viewer", "ben"), ("doc:plan", "editor", "asha"), ("doc:diary", "viewer", "carl")] {
        relations.asked = 0;
        let chain = relations.check(thing, relation, person, &[]);
        println!("{person} {relation} of {thing}: {} ({} checks)", answer(&chain), relations.asked);
        for (thing, relation, who) in chain.unwrap_or_default() {
            println!("     because {thing} {relation} {who}");
        }
    }
    relations.facts.remove(&("group:leads", "member", "carl"));
    println!("carl leaves the leads: {}", answer(&relations.check("doc:plan", "viewer", "carl", &[])));
}
