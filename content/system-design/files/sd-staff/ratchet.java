// 8.15 Staff level design
// Program "ratchet" in Java, from the Brainy Bytes System Design subject.
// Run it with java ratchet.java (Java 21 or newer).

// A ratchet turns in one direction only. The number of old calls may fall and may never rise again.
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    static final Map<String, Integer> ALLOWED = new HashMap<>(Map.of("shop", 14, "search", 6, "billing", 9));

    record Change(String what, Map<String, Integer> counted) {}

    static boolean check(Map<String, Integer> counted) {
        boolean ok = true;
        for (var entry : new TreeMap<>(counted).entrySet()) {
            String team = entry.getKey();
            int now = entry.getValue(), limit = ALLOWED.getOrDefault(team, 0);
            if (now > limit) {
                ok = false;
                System.out.println("  " + team + ": " + now + " old calls, allowed are " + limit + ". Use the new login instead.");
            } else if (now < limit) {
                ALLOWED.put(team, now);
                System.out.println("  " + team + ": " + limit + " down to " + now + ", and that is the new limit");
            }
        }
        return ok;
    }

    public static void main(String[] args) {
        var changes = List.of(
                new Change("shop moves five pages", Map.of("shop", 9, "search", 6, "billing", 9)),
                new Change("search copies an old example", Map.of("shop", 9, "search", 7, "billing", 9)),
                new Change("a new team starts with the old way", Map.of("shop", 9, "search", 6, "billing", 9, "coupons", 1)),
                new Change("billing is finished", Map.of("shop", 9, "search", 6, "billing", 0)),
                new Change("shop goes back a little", Map.of("shop", 11, "search", 6, "billing", 0)));
        for (var change : changes) {
            System.out.println(change.what());
            System.out.println(check(change.counted()) ? "  merged" : "  stopped");
        }
        System.out.println("left: " + ALLOWED.values().stream().mapToInt(n -> n).sum() + " of 29");
    }
}
