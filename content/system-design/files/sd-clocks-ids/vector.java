// 4.2 Time, order and unique ids
// Program "vector" in Java, from the Brainy Bytes System Design subject.
// Run it with java vector.java (Java 21 or newer).

// Vector clocks: one counter for each participant. Now "neither knew of the other" becomes visible.
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

public class Main {
    record Version(Map<String, Integer> clock, String value) {
        public String toString() {
            return "(" + text(clock) + ", " + value + ")";
        }
    }

    static String text(Map<String, Integer> clock) {
        return clock.toString().replace("=", ": ");
    }

    static TreeSet<String> names(Map<String, Integer> a, Map<String, Integer> b) {
        var names = new TreeSet<>(a.keySet());
        names.addAll(b.keySet());
        return names;
    }

    static Map<String, Integer> merge(Map<String, Integer> a, Map<String, Integer> b) {
        Map<String, Integer> all = new LinkedHashMap<>();
        for (String k : names(a, b)) all.put(k, Math.max(a.getOrDefault(k, 0), b.getOrDefault(k, 0)));
        return all;
    }

    static String compare(Map<String, Integer> a, Map<String, Integer> b) {
        boolean less = names(a, b).stream().allMatch(k -> a.getOrDefault(k, 0) <= b.getOrDefault(k, 0));
        boolean more = names(a, b).stream().allMatch(k -> a.getOrDefault(k, 0) >= b.getOrDefault(k, 0));
        return less && more ? "the same" : less ? "before" : more ? "after" : "concurrent";
    }

    // One key in a store that keeps every version it cannot put in order.
    static class Basket {
        final List<Version> versions = new ArrayList<>();

        // The merged clock of all versions. The values are in the list of versions.
        Map<String, Integer> read() {
            Map<String, Integer> seen = Map.of();
            for (Version v : versions) seen = merge(seen, v.clock());
            return seen;
        }

        void write(String me, Map<String, Integer> seen, String value) {
            Map<String, Integer> clock = new LinkedHashMap<>(seen);
            clock.merge(me, 1, Integer::sum);
            versions.removeIf(v -> compare(v.clock(), clock).equals("before"));
            versions.add(new Version(clock, value));
        }
    }

    public static void main(String[] args) {
        var b = new Basket();
        b.write("phone", Map.of(), "milk");
        System.out.println("phone writes milk:             " + b.versions);
        Map<String, Integer> seen = b.read();                   // both devices read this version
        b.write("phone", seen, "milk, tea");
        System.out.println("phone adds tea:                " + b.versions);
        b.write("laptop", seen, "milk, rice");                  // the laptop did not know of the tea
        System.out.println("laptop adds rice, unaware:");
        for (Version v : b.versions) System.out.println("     " + text(v.clock()) + " " + v.value());
        System.out.println("the two are " + compare(b.versions.get(0).clock(), b.versions.get(1).clock()));
        b.write("phone", b.read(), "milk, tea, rice");          // a person or a program has put them together
        System.out.println("after merging:                 " + b.versions);
    }
}
