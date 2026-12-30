// 7.1 Observability: seeing inside a running system
// Program "hist" in Java, from the Brainy Bytes System Design subject.
// Run it with java hist.java (Java 21 or newer).

// Three servers report how long their requests took. What is the p99 of all of them together?
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.TreeMap;

public class Main {
    /** The value that q percent of the requests do not exceed. */
    static int p(List<Integer> values, double q) {
        return values.stream().sorted().toList().get((int) Math.ceil(q / 100 * values.size()) - 1);
    }

    static List<Integer> server(int n, int quick, int slowOnes, int slow) {
        var values = new ArrayList<>(Collections.nCopies(n, quick));
        values.addAll(Collections.nCopies(slowOnes, slow));
        return values;
    }

    public static void main(String[] args) {
        var busy = server(980, 20, 20, 900);              // 1,000 requests, 2 percent are very slow
        var calm = server(99, 15, 1, 40);                 // 100 requests
        var idle = server(99, 15, 1, 30);                 // 100 requests
        var servers = List.of(busy, calm, idle);

        var each = servers.stream().map(s -> p(s, 99)).toList();
        System.out.println("p99 of each server : " + each);
        System.out.println("average of the p99s: " + each.stream().mapToInt(x -> x).sum() / 3);
        System.out.println("p99 of all requests: " + p(servers.stream().flatMap(List::stream).toList(), 99));

        int[] bounds = {25, 50, 100, 500, 1000};          // each server only counts how many requests were at most this slow
        var total = new TreeMap<Integer, Integer>();
        for (var server : servers) {
            for (int bound : bounds) {
                int count = (int) server.stream().filter(ms -> ms <= bound).count();
                total.merge(bound, count, Integer::sum);
            }
        }
        System.out.println("buckets added up   : " + total.toString().replace("=", ": "));

        double rank = 0.99 * total.get(1000);
        int i = 0;
        while (total.get(bounds[i]) < rank) i++;
        int low = bounds[i - 1], high = bounds[i];
        int below = total.get(low);
        double guess = low + (high - low) * (rank - below) / (total.get(high) - below);
        System.out.printf("p99 from buckets   : between %d and %d ms, estimated %.0f%n", low, high, guess);
    }
}
