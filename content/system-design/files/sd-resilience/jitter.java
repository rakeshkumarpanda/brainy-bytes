// 6.7 Resilience: when the neighbours are in trouble
// Program "jitter" in Java, from the Brainy Bytes System Design subject.
// Run it with java jitter.java (Java 21 or newer).

// 1,000 clients fail in the same moment. When do they come back? We count the arrivals in each 100 ms.
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Random;
import java.util.TreeMap;
import java.util.function.IntToDoubleFunction;

public class Main {
    static TreeMap<Integer, Integer> arrivals(IntToDoubleFunction pause) {
        TreeMap<Integer, Integer> buckets = new TreeMap<>();
        for (int client = 0; client < 1000; client++) {
            double t = 0;
            for (int attempt = 0; attempt < 4; attempt++) {
                t += pause.applyAsDouble(attempt);
                buckets.merge((int) (t / 100), 1, Integer::sum);
            }
        }
        return buckets;
    }

    public static void main(String[] args) {
        Random random = new Random(7);
        Map<String, IntToDoubleFunction> ways = new LinkedHashMap<>();
        ways.put("always 1 second", a -> 1000);
        ways.put("1, 2, 4, 8 seconds", a -> 1000 << a);
        ways.put("the same with chance", a -> random.nextDouble() * (1000 << a));
        for (var way : ways.entrySet()) {
            var b = arrivals(way.getValue());
            System.out.printf("%-22s largest crowd in 100 ms: %5d   last arrival after %.0f s%n",
                    way.getKey(), Collections.max(b.values()), b.lastKey() / 10.0);
        }
    }
}
