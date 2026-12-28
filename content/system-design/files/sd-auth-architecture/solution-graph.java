// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: Is there a path?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-graph.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Fact(String who, String what) {}

static List<String> may(List<Fact> facts, String person, String thing) {
    List<Fact> sorted = new ArrayList<>(facts);
    sorted.sort(Comparator.comparing(Fact::what));
    List<List<String>> chains = List.of(List.of(person));   // in alphabetical order on every level
    Set<String> seen = new HashSet<>(Set.of(person));
    while (!chains.isEmpty()) {
        List<List<String>> longer = new ArrayList<>();
        for (List<String> chain : chains) {
            for (Fact fact : sorted) {
                if (!fact.who().equals(chain.get(chain.size() - 1)) || !seen.add(fact.what())) continue;
                List<String> next = new ArrayList<>(chain);
                next.add(fact.what());
                if (fact.what().equals(thing)) return next;
                longer.add(next);
            }
        }
        chains = longer;
    }
    return null;
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("may(List.of(new Fact(\"carl\", \"leads\"), new Fact(\"leads\", \"team\"), new Fact(\"team\", \"tea\"), new Fact(\"tea\", \"plan\")), \"carl\", \"plan\")", "[carl, leads, team, tea, plan]", () -> may(List.of(new Fact("carl", "leads"), new Fact("leads", "team"), new Fact("team", "tea"), new Fact("tea", "plan")), "carl", "plan"));
        check("may(List.of(new Fact(\"carl\", \"leads\"), new Fact(\"team\", \"tea\"), new Fact(\"tea\", \"plan\")), \"carl\", \"plan\")", "null", () -> may(List.of(new Fact("carl", "leads"), new Fact("team", "tea"), new Fact("tea", "plan")), "carl", "plan"));
        check("may(List.of(new Fact(\"a\", \"g\"), new Fact(\"g\", \"h\"), new Fact(\"h\", \"g\"), new Fact(\"h\", \"d\")), \"a\", \"d\")", "[a, g, h, d]", () -> may(List.of(new Fact("a", "g"), new Fact("g", "h"), new Fact("h", "g"), new Fact("h", "d")), "a", "d"));
        check("may(List.of(new Fact(\"a\", \"z\"), new Fact(\"a\", \"b\"), new Fact(\"z\", \"d\"), new Fact(\"b\", \"d\")), \"a\", \"d\")", "[a, b, d]", () -> may(List.of(new Fact("a", "z"), new Fact("a", "b"), new Fact("z", "d"), new Fact("b", "d")), "a", "d"));
        check("may(List.of(new Fact(\"a\", \"b\"), new Fact(\"b\", \"c\"), new Fact(\"c\", \"d\"), new Fact(\"a\", \"z\"), new Fact(\"z\", \"d\")), \"a\", \"d\")", "[a, z, d]", () -> may(List.of(new Fact("a", "b"), new Fact("b", "c"), new Fact("c", "d"), new Fact("a", "z"), new Fact("z", "d")), "a", "d"));
        check("may(List.of(new Fact(\"g\", \"h\"), new Fact(\"h\", \"g\")), \"a\", \"g\")", "null", () -> may(List.of(new Fact("g", "h"), new Fact("h", "g")), "a", "g"));
    }
}
