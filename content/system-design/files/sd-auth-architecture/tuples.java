// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "tuples" in Java, from the Brainy Bytes System Design subject.
// Run it with java tuples.java (Java 21 or newer).

// Relations as facts, in the style of Zanzibar. Who can see a document?
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

public class Main {
    record Fact(String thing, String relation, String who) {
        @Override public String toString() { return thing + " " + relation + " " + who; }
    }

    static final List<Fact> facts = new ArrayList<>(List.of(
            new Fact("doc:diary", "owner", "asha"), new Fact("doc:plan", "owner", "ben"), new Fact("doc:plan", "parent", "folder:tea"),
            new Fact("folder:tea", "viewer", "group:team#member"), new Fact("group:leads", "member", "carl"),
            new Fact("group:team", "member", "asha"), new Fact("group:team", "member", "group:leads#member")));
    // rules: an owner is an editor, an editor is a viewer, and who can view the folder can view its documents
    static final Map<String, String> stronger = Map.of("viewer", "editor", "editor", "owner");
    static int asked = 0;

    static List<Fact> longer(List<Fact> path, Fact fact) {
        List<Fact> step = new ArrayList<>(path);
        step.add(fact);
        return step;
    }

    /** Return the chain of facts that gives this person the relation, or null. */
    static List<Fact> check(String thing, String relation, String person, List<Fact> path) {
        asked++;
        if (path.size() > 8) return null;                       // groups may contain each other, so stop somewhere
        for (Fact fact : facts) {
            if (!fact.thing().equals(thing) || !fact.relation().equals(relation)) continue;
            List<Fact> step = longer(path, fact);
            if (fact.who().equals(person)) return step;
            if (fact.who().contains("#")) {                     // a whole group: ask whether the person is in it
                String[] group = fact.who().split("#");
                List<Fact> found = check(group[0], group[1], person, step);
                if (found != null) return found;
            }
        }
        if (stronger.containsKey(relation)) {
            List<Fact> found = check(thing, stronger.get(relation), person, path);
            if (found != null) return found;
        }
        if (relation.equals("viewer")) {
            for (Fact fact : facts) {
                if (fact.thing().equals(thing) && fact.relation().equals("parent")) {
                    return check(fact.who(), "viewer", person, longer(path, fact));
                }
            }
        }
        return null;
    }

    public static void main(String[] args) {
        String[][] questions = {{"doc:plan", "viewer", "carl"}, {"doc:plan", "viewer", "ben"}, {"doc:plan", "editor", "asha"}, {"doc:diary", "viewer", "carl"}};
        for (String[] q : questions) {
            asked = 0;
            List<Fact> chain = check(q[0], q[1], q[2], List.of());
            System.out.println(q[2] + " " + q[1] + " of " + q[0] + ": " + (chain != null ? "yes" : "no") + " (" + asked + " checks)");
            if (chain != null) {
                for (Fact step : chain) System.out.println("     because " + step);
            }
        }
        facts.remove(new Fact("group:leads", "member", "carl"));
        System.out.println("carl leaves the leads: " + (check("doc:plan", "viewer", "carl", List.of()) != null ? "yes" : "no"));
    }
}
