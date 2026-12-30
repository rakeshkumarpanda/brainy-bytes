// 1.3 Latency numbers, percentiles and estimation
// Program "latency" in Java, from the Brainy Bytes System Design subject.
// Run it with java latency.java (Java 21 or newer).

// Peter Norvig's approximate timings, and the same numbers if 1 nanosecond lasted 1 second.
import java.util.List;

public class Main {
    record Timing(String name, double ns) {}

    record Unit(String name, int seconds) {}

    static final List<Unit> UNITS = List.of(
            new Unit("years", 31_536_000), new Unit("days", 86_400), new Unit("hours", 3_600), new Unit("minutes", 60));

    static String human(double seconds) {
        for (Unit unit : UNITS) {
            if (seconds >= unit.seconds()) return String.format("%.1f %s", seconds / unit.seconds(), unit.name());
        }
        return String.format("%.1f seconds", seconds);
    }

    public static void main(String[] args) {
        var table = List.of(
                new Timing("L1 cache read", 0.5), new Timing("main memory read", 100),
                new Timing("send 2 KB over 1 Gbps", 20_000), new Timing("read 1 MB from memory", 250_000),
                new Timing("disk seek", 8_000_000), new Timing("read 1 MB from disk", 20_000_000),
                new Timing("US to Europe and back", 150_000_000));
        for (Timing t : table) {
            String ns = String.format(t.ns() < 1 ? "%.1f" : "%,.0f", t.ns());
            System.out.printf("%-24s %13s ns   like %s%n", t.name(), ns, human(t.ns()));
        }
    }
}
