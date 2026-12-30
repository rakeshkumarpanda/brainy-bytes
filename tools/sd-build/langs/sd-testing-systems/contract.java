//@note The answers are maps, as if they came from JSON, because a map can lose a field. The shop reads each field through the function field, and so the stand-in learns what was used.
//@varies The words for the kinds are those of Java, String and Integer. The verdicts are the same.
// The shop writes down what it needs by testing itself against a stand-in. The price service then has to pass the list.
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.TreeSet;

public class Main {
    interface Answer { Object field(String name); }
    interface Prices { Answer get(String path); }
    record Promise(String path, Map<String, String> needs) {}

    static final List<Promise> contract = new ArrayList<>();

    static String kind(Object value) {
        if (value == null) return "missing";
        return value instanceof Integer ? "Integer" : "String";
    }

    /** Answers like the price service and remembers what was asked and what was used. */
    static class StandIn implements Prices {
        private final String path;
        private final Map<String, Object> answer;
        private final TreeSet<String> used = new TreeSet<>();

        StandIn(String path, Map<String, Object> answer) {
            this.path = path;
            this.answer = answer;
        }

        public Answer get(String path) {
            if (!path.equals(this.path)) throw new IllegalArgumentException("nobody expected the question " + path);
            return name -> {
                used.add(name);
                return answer.get(name);
            };
        }

        void writeDown() {
            var needs = new TreeMap<String, String>();
            for (String name : used) needs.put(name, kind(answer.get(name)));
            contract.add(new Promise(path, needs));
        }
    }

    static String label(Prices prices, int item) {                       // the code of the shop
        Answer p = prices.get("/price/" + item);
        return String.format("%s: %.2f", p.field("title"), (Integer) p.field("cents") / 100.0);
    }

    static List<String> verify(Map<String, Object> answer) {             // runs in the build of the price service
        var problems = new ArrayList<String>();
        for (Promise c : contract) {
            c.needs().forEach((name, kind) -> {
                String got = kind(answer.get(name));
                if (!got.equals(kind)) problems.add(name + " should be " + kind + ", is " + got);
            });
        }
        return problems;
    }

    public static void main(String[] args) {
        var prices = new StandIn("/price/7", Map.of("title", "Atlas", "cents", 1250, "currency", "EUR"));
        System.out.println("test of the shop: " + label(prices, 7));
        prices.writeDown();
        System.out.println("contract: " + contract);

        var versions = new LinkedHashMap<String, Map<String, Object>>();
        versions.put("today", Map.of("title", "Atlas", "cents", 1250, "currency", "EUR"));
        versions.put("new field weight, currency dropped", Map.of("title", "Atlas", "cents", 1250, "weight", 800));
        versions.put("cents became text", Map.of("title", "Atlas", "cents", "1250", "currency", "EUR"));
        versions.put("cents renamed to amount", Map.of("title", "Atlas", "amount", 1250, "currency", "EUR"));
        versions.forEach((name, answer) -> {
            var problems = verify(answer);
            System.out.printf("%-36s %s%n", name, problems.isEmpty() ? "all fine" : problems);
        });
    }
}
