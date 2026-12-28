// 8.15 Staff level design
// Program "plan" in Java, from the Brainy Bytes System Design subject.
// Run it with java plan.java (Java 21 or newer).

// Which work decides when the programme ends? Weeks and dependencies of the example.
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedList;
import java.util.List;
import java.util.Map;

public class Main {
    record Piece(int weeks, List<String> needs) {}

    record Plan(int weeks, List<String> path) {}

    /** The piece that ends last, or null if there is none. */
    static String latest(Collection<String> names, Map<String, Integer> end) {
        return names.stream().max(Comparator.comparing(end::get)).orElse(null);
    }

    static Plan plan(Map<String, Piece> work) {
        var end = new HashMap<String, Integer>();
        var before = new HashMap<String, String>();
        work.forEach((name, piece) -> {                              // the list is written so that needs come first
            String last = latest(piece.needs(), end);
            before.put(name, last);
            end.put(name, (last == null ? 0 : end.get(last)) + piece.weeks());
        });
        var path = new LinkedList<String>();
        for (String name = latest(end.keySet(), end); name != null; name = before.get(name)) path.addFirst(name);
        return new Plan(end.get(path.getLast()), path);
    }

    public static void main(String[] args) {
        var work = new LinkedHashMap<String, Piece>();
        work.put("agree on the design", new Piece(3, List.of()));
        work.put("build the new login", new Piece(8, List.of("agree on the design")));
        work.put("write the tool", new Piece(5, List.of("agree on the design")));
        work.put("pilot with payments", new Piece(4, List.of("build the new login")));
        work.put("move seven easy teams", new Piece(6, List.of("write the tool", "pilot with payments")));
        work.put("move the old app", new Piece(9, List.of("pilot with payments")));
        work.put("switch off", new Piece(2, List.of("move seven easy teams", "move the old app")));

        var plan = plan(work);
        System.out.println(plan.weeks() + " weeks: " + String.join(" > ", plan.path()));
        for (String name : work.keySet()) {
            var changed = new LinkedHashMap<>(work);
            changed.put(name, new Piece(work.get(name).weeks() + 3, work.get(name).needs()));
            System.out.printf("three weeks late: %-22s the end moves by %d%n", name, plan(changed).weeks() - plan.weeks());
        }
    }
}
