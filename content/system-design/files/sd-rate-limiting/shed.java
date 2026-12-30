// 2.6 Rate limiting and load shedding
// Program "shed" in Java, from the Brainy Bytes System Design subject.
// Run it with java shed.java (Java 21 or newer).

// A server that can do 100 requests per second. Three kinds of requests, and the load grows.
import java.util.ArrayList;
import java.util.List;

public class Main {
    static final int CAPACITY = 100;

    record Kind(String name, int requests) {}

    static List<Integer> blind(List<Kind> load) {
        int total = 0;
        for (Kind kind : load) total += kind.requests();
        double share = Math.min(1, (double) CAPACITY / total);                  // everybody loses the same part
        List<Integer> served = new ArrayList<>();
        for (Kind kind : load) served.add((int) Math.round(kind.requests() * share));
        return served;
    }

    static List<Integer> byImportance(List<Kind> load) {
        int left = CAPACITY;
        List<Integer> served = new ArrayList<>();
        for (Kind kind : load) {                                                // the list is sorted, the most important first
            int now = Math.min(kind.requests(), left);
            served.add(now);
            left -= now;
        }
        return served;
    }

    public static void main(String[] args) {
        List<Kind> kinds = List.of(new Kind("pay", 20), new Kind("browse", 50), new Kind("report", 30));   // requests per second on a normal day
        System.out.println("load   wanted pay/browse/report   refuse blindly   refuse the least important");
        for (double times : new double[] {1, 1.5, 2, 4}) {
            List<Kind> load = new ArrayList<>();
            List<Integer> wanted = new ArrayList<>();
            for (Kind kind : kinds) {
                int n = (int) Math.round(kind.requests() * times);
                load.add(new Kind(kind.name(), n));
                wanted.add(n);
            }
            System.out.printf("x%-4s  %-26s %-16s %s%n", times, wanted, blind(load), byImportance(load));
        }
    }
}
