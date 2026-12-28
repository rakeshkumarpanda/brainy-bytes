// 7.1 Observability: seeing inside a running system
// Program "cardinality" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java cardinality.java (Java 21 or newer).

// What one label costs. A tiny metrics store keeps one counter with 60 values for each combination of labels.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.IntStream;

public class Main {
    record Label(String name, String value) {}
    record LabelSet(String name, List<String> values) {}
    record Cost(int series, double bytes) {}

    static List<String> numbered(String form, int n) {
        return IntStream.range(0, n).mapToObj(i -> String.format(form, i)).toList();
    }

    /** Every combination of the values. */
    static List<List<Label>> product(List<LabelSet> sets) {
        List<List<Label>> combinations = List.of(List.of());
        for (var set : sets) {
            var longer = new ArrayList<List<Label>>();
            for (var combination : combinations) {
                for (String value : set.values()) {
                    var next = new ArrayList<>(combination);
                    next.add(new Label(set.name(), value));
                    longer.add(List.copyOf(next));
                }
            }
            combinations = longer;
        }
        return combinations;
    }

    static long memory() {
        System.gc();
        return Runtime.getRuntime().totalMemory() - Runtime.getRuntime().freeMemory();
    }

    /** Create every series that these labels can produce and measure the memory. */
    static Cost store(List<LabelSet> sets) {
        long before = memory();
        Map<List<Label>, double[]> series = new HashMap<>();
        for (var labels : product(sets)) {
            series.put(labels, new double[60]);                    // the last hour, one value per minute
        }
        long used = memory() - before;
        return new Cost(series.size(), used);
    }

    public static void main(String[] args) {
        var all = List.of(
            new LabelSet("route", numbered("/api/v1/endpoint-%d", 20)),
            new LabelSet("status", List.of("200", "400", "404", "500", "503")),
            new LabelSet("pod", numbered("orders-7c9f-%03d", 10)),
            new LabelSet("user", numbered("user-%06d", 100)));     // only 100 of them, for this small test

        store(all.subList(0, 1));                                  // once for nothing, so that all code is loaded
        double each = 0;
        for (int i = 1; i <= all.size(); i++) {
            var set = all.get(i - 1);
            var cost = store(all.subList(0, i));
            each = cost.bytes() / cost.series();
            System.out.printf("+ %-7s %4d values   %,8d series   about %,8d KB%n",
                set.name(), set.values().size(), cost.series(), Math.round(cost.bytes() / 10_000) * 10);
        }

        System.out.printf("one series costs about %d bytes here%n", Math.round(each / 100) * 100);
        long real = 20L * 5 * 10 * 1_000_000;
        System.out.printf("with a million real users: %,d series, about %.1f TB%n", real, real * each / 1e12);
    }
}
