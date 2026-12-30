// 7.7 Compute, autoscaling and cost
// Program "unit" in Java, from the Brainy Bytes System Design subject.
// Run it with java unit.java (Java 21 or newer).

// From a pile of bills to one number that means something: the cost of one order.
import java.util.LinkedHashMap;
import java.util.List;

public class Main {
    record Line(String team, String kind, int dollars) {}

    record Month(String name, int orders, int dollars) {}

    public static void main(String[] args) {
        var bill = List.of(                                          // team tag, kind, dollars in this month
                new Line("orders", "server", 5200), new Line("orders", "database", 3900),
                new Line("search", "server", 2600), new Line("photos", "traffic", 3100),
                new Line("shared", "network", 1500), new Line(null, "server", 1700));
        int total = bill.stream().mapToInt(Line::dollars).sum();
        for (var m : List.of(new Month("May", 400_000, 16_000), new Month("June", 520_000, total))) {
            System.out.printf("%s: %d dollars, %d orders, %.2f cents per order%n",
                    m.name(), m.dollars(), m.orders(), 100.0 * m.dollars() / m.orders());
        }

        var direct = new LinkedHashMap<String, Integer>();
        for (var line : bill) direct.merge(line.team(), line.dollars(), Integer::sum);
        int unknown = direct.remove(null), shared = direct.remove("shared");
        System.out.printf("without a tag: %.0f%% of the bill%n", 100.0 * unknown / total);
        int base = direct.values().stream().mapToInt(d -> d).sum();
        direct.forEach((team, dollars) -> {
            double part = (double) shared * dollars / base;          // shared costs follow the direct ones
            System.out.printf("%s: %d + %.0f shared = %.0f%n", team, dollars, part, dollars + part);
        });
    }
}
