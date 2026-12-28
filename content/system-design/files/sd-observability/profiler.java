// 7.1 Observability: seeing inside a running system
// Program "profiler" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java profiler.java (Java 21 or newer).

// A sampling profiler in a few lines. A second thread looks 200 times a second at what the first one is doing.
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

public class Main {
    static long tax(int price) {
        long sum = 0;
        for (int i = 0; i < 1000; i++) sum += price * i % 7;
        return sum;
    }

    static String formatLine(int item) {
        String text = "";
        for (int i = 0; i < 400; i++) {
            text += (char) (65 + (item + i) % 26);                 // builds a text letter by letter, a slow habit
        }
        return text;
    }

    static long report(int items) {
        long total = 0;
        for (int item = 0; item < items; item++) {
            total += tax(item) + formatLine(item).length();
        }
        return total;
    }

    static volatile long result;                                   // Java must not leave out a calculation that nobody uses
    static final Map<String, Integer> seen = new ConcurrentHashMap<>();

    static void look(Thread main) {
        try {
            while (true) {
                Thread.sleep(5);
                var stack = new ArrayList<String>();
                for (var frame : main.getStackTrace()) {
                    if (List.of("tax", "formatLine", "report").contains(frame.getMethodName())) stack.addFirst(frame.getMethodName());
                }
                if (!stack.isEmpty()) seen.merge(String.join(" > ", stack), 1, Integer::sum);
            }
        } catch (InterruptedException e) {
            // the work is done
        }
    }

    public static void main(String[] args) throws InterruptedException {
        Thread main = Thread.currentThread();
        var watcher = Thread.ofPlatform().start(() -> look(main));
        long end = System.nanoTime() + 2_000_000_000L;
        while (System.nanoTime() < end) result += report(50);
        watcher.interrupt();
        watcher.join();

        int total = seen.values().stream().mapToInt(n -> n).sum();
        System.out.println("samples: about " + Math.round(total / 100.0) * 100);
        seen.entrySet().stream().sorted(Map.Entry.<String, Integer>comparingByValue().reversed()).forEach(entry ->
            System.out.printf("%4.0f%%  %s%n", 100.0 * entry.getValue() / total, entry.getKey()));
    }
}
