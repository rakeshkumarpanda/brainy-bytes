// 6.8 Monolith to microservices and back
// Program "lockstep" in Java, from the Brainy Bytes System Design subject.
// Run it with java lockstep.java (Java 21 or newer).

// Who has to be released together? The history of releases knows it better than any drawing.
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.TreeMap;

public class Main {
    record Pair(String a, String b) {}

    static final List<List<String>> RELEASES = List.of(     // the services that went out on the same day for the same wish
        List.of("orders", "customers", "mail"), List.of("orders", "customers"), List.of("catalogue"),
        List.of("orders", "customers", "stock"), List.of("catalogue"), List.of("stock"),
        List.of("orders", "customers"), List.of("catalogue"), List.of("mail"), List.of("orders", "customers"));

    public static void main(String[] args) {
        var alone = new TreeMap<String, Integer>();
        var times = new TreeMap<String, Integer>();
        var pairs = new LinkedHashMap<Pair, Integer>();
        for (var release : RELEASES) {
            for (String s : release) {
                times.merge(s, 1, Integer::sum);
                alone.merge(s, release.size() == 1 ? 1 : 0, Integer::sum);
            }
            var names = release.stream().sorted().toList();
            for (int i = 0; i < names.size(); i++) {
                for (int j = i + 1; j < names.size(); j++) {
                    pairs.merge(new Pair(names.get(i), names.get(j)), 1, Integer::sum);
                }
            }
        }

        for (String s : times.keySet()) {
            System.out.printf("%-10s released %d times, alone %d times%n", s, times.get(s), alone.get(s));
        }
        var most = pairs.keySet().stream().sorted(Comparator.comparing(pair -> -pairs.get(pair))).limit(3).toList();
        for (var pair : most) {
            String a = pair.a(), b = pair.b();
            int n = pairs.get(pair);
            double share = (double) n / (times.get(a) + times.get(b) - n);
            System.out.printf("%s + %s: together %d times, %.0f%% of all releases of either%n", a, b, n, 100 * share);
        }
    }
}
