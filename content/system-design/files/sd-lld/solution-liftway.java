// 8.14 The low level design round
// Assignment: Which floors does the lift visit?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-liftway.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Object> visits(int floor, List<Integer> calls) {
    TreeSet<Integer> below = new TreeSet<>(), above = new TreeSet<>();
    List<Integer> order = new ArrayList<>();
    for (int f : calls) {
        if (f < floor) below.add(f);
        else if (f > floor) above.add(f);
    }
    if (calls.contains(floor)) order.add(floor);
    List<Integer> down = new ArrayList<>(below.descendingSet()), up = new ArrayList<>(above);
    boolean downFirst = !down.isEmpty() && (up.isEmpty() || floor - down.get(0) <= up.get(0) - floor);
    order.addAll(downFirst ? down : up);
    order.addAll(downFirst ? up : down);
    int way = 0, at = floor;
    for (int f : order) {
        way += Math.abs(f - at);
        at = f;
    }
    return List.of(order, way);
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("visits(3, List.of(5, 2, 8, 1))", "[[2, 1, 5, 8], 9]", () -> visits(3, List.of(5, 2, 8, 1)));
        check("visits(4, List.of(7, 1, 5))", "[[5, 7, 1], 9]", () -> visits(4, List.of(7, 1, 5)));
        check("visits(5, List.of(6, 4, 5, 6))", "[[5, 4, 6], 3]", () -> visits(5, List.of(6, 4, 5, 6)));
        check("visits(2, List.of())", "[[], 0]", () -> visits(2, List.of()));
    }
}
