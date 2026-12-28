// 1.2 Networking that changes designs
// Program "calls" in Java, from the Brainy Bytes System Design subject.
// Run it with java calls.java (Java 21 or newer).

// A checkout page makes six calls. Each needs some milliseconds and the results of other calls.
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Call(String name, int ms, List<String> needs) {}      // needs: the calls that must be ready first

    public static void main(String[] args) {
        var calls = List.of(
                new Call("user", 20, List.of()),
                new Call("cart", 30, List.of("user")),
                new Call("stock", 40, List.of("cart")),
                new Call("prices", 25, List.of("cart")),
                new Call("tax", 15, List.of("prices")),
                new Call("recommend", 60, List.of("user")));

        Map<String, Integer> done = new HashMap<>();
        int inARow = 0, last = 0;
        for (Call call : calls) {
            int start = 0;
            for (String need : call.needs()) start = Math.max(start, done.get(need));    // wait for the slowest thing it needs
            int ready = start + call.ms();
            done.put(call.name(), ready);
            System.out.printf("%-10s starts at %3d ms, ready at %3d ms%n", call.name(), start, ready);
            inARow += call.ms();
            last = Math.max(last, ready);
        }
        System.out.println("one after another " + inARow + " ms, as early as possible " + last + " ms");
    }
}
