// 6.6 Anatomy of a production service
// Program "settings" in Java, from the Brainy Bytes System Design subject.
// Run it with java settings.java (Java 21 or newer).

// Read the settings once, at the start, and refuse to start when they are wrong.
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.IntPredicate;

public class Main {
    static class Loader {
        final Map<String, Object> settings = new LinkedHashMap<>();
        final List<String> problems = new ArrayList<>();
        private final Map<String, String> env;

        Loader(Map<String, String> env) {
            this.env = env;
            take("DATABASE_URL");
            take("POOL_SIZE", "10", v -> 1 <= v && v <= 100);
            take("PAYMENT_TIMEOUT_MS", "800", v -> v > 0);
        }

        private void take(String name) {
            if (env.containsKey(name)) settings.put(name, env.get(name));
            else problems.add(name + " is missing");
        }

        private void take(String name, String standard, IntPredicate ok) {
            String raw = env.getOrDefault(name, standard);
            try {
                int value = Integer.parseInt(raw);
                if (!ok.test(value)) problems.add(name + " has the impossible value " + value);
                settings.put(name, value);
            } catch (NumberFormatException e) {
                problems.add(name + " should be int, got '" + raw + "'");
            }
        }
    }

    static String shown(Map<String, Object> settings) {
        List<String> out = new ArrayList<>();
        for (String name : settings.keySet()) out.add(name + ": " + (name.contains("URL") ? "***" : settings.get(name)));
        return "{" + String.join(", ", out) + "}";
    }

    public static void main(String[] args) {
        for (var env : List.of(Map.of("DATABASE_URL", "postgres://app:secret@db/shop", "POOL_SIZE", "20"),
                Map.of("POOL_SIZE", "2O", "PAYMENT_TIMEOUT_MS", "0"))) {
            Loader loader = new Loader(env);
            if (loader.problems.isEmpty()) {
                System.out.println("start with " + shown(loader.settings));
            } else {
                System.out.println("refuse to start:");
                for (String problem : loader.problems) System.out.println("  - " + problem);
            }
        }
    }
}
