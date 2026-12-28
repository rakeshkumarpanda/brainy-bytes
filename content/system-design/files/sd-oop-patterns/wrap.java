// 8.13 Object oriented design and patterns
// Program "wrap" in Java, from the Brainy Bytes System Design subject.
// Run it with java wrap.java (Java 21 or newer).

// Three wrappers with the same method as the service. Two orders of putting them on, and what the log sees.
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    interface Menus {
        String get(String day) throws IOException;
    }

    static class MenuService implements Menus {
        int failures, calls = 0;

        MenuService(int failures) { this.failures = failures; }

        public String get(String day) throws IOException {
            calls++;
            if (failures > 0) {
                failures--;
                throw new IOException("no answer");
            }
            return "menu of " + day;
        }
    }

    static class Log implements Menus {
        private final Menus inner;
        final List<String> lines = new ArrayList<>();

        Log(Menus inner) { this.inner = inner; }

        public String get(String day) throws IOException {
            lines.add(day);
            return inner.get(day);
        }
    }

    static class Cache implements Menus {
        private final Menus inner;
        private final Map<String, String> kept = new HashMap<>();

        Cache(Menus inner) { this.inner = inner; }

        public String get(String day) throws IOException {
            if (!kept.containsKey(day)) kept.put(day, inner.get(day));
            return kept.get(day);
        }
    }

    static class Retry implements Menus {
        private final Menus inner;
        private final int times;

        Retry(Menus inner, int times) {
            this.inner = inner;
            this.times = times;
        }

        public String get(String day) throws IOException {
            for (int n = 1; ; n++) {
                try {
                    return inner.get(day);
                } catch (IOException e) {
                    if (n == times) throw e;
                }
            }
        }
    }

    public static void main(String[] args) throws IOException {
        var service = new MenuService(2);
        var log = new Log(new Cache(new Retry(service, 3)));
        System.out.println(log.get("Monday") + " / " + log.get("Monday"));
        System.out.println("log outside: " + log.lines.size() + " lines, " + service.calls + " real calls");

        service = new MenuService(2);
        log = new Log(service);
        var menu = new Cache(new Retry(log, 3));
        System.out.println(menu.get("Monday") + " / " + menu.get("Monday"));
        System.out.println("log inside:  " + log.lines.size() + " lines, " + service.calls + " real calls");
    }
}
