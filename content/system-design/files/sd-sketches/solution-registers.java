// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Count with registers. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-registers.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Integer> add(List<Integer> regs, String bits, int b) {
    int i = Integer.parseInt(bits.substring(0, b), 2);
    String rest = bits.substring(b) + "1";    // the 1 at the end stands for the case that there is none
    List<Integer> out = new ArrayList<>(regs);
    out.set(i, Math.max(out.get(i), rest.indexOf('1') + 1));
    return out;
}

static List<Integer> merge(List<Integer> x, List<Integer> y) {
    List<Integer> out = new ArrayList<>();
    for (int i = 0; i < x.size(); i++) out.add(Math.max(x.get(i), y.get(i)));
    return out;
}

static double estimate(List<Integer> regs, double alpha) {
    int m = regs.size(), empty = Collections.frequency(regs, 0);
    double sum = 0;
    for (int r : regs) sum += Math.pow(2, -r);
    double e = alpha * m * m / sum;
    if (e <= 2.5 * m && empty > 0) e = m * Math.log((double) m / empty);
    return Math.round(e * 10) / 10.0;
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
        check("add(List.of(0, 0, 0, 0), \"10001\", 2)", "[0, 0, 3, 0]", () -> add(List.of(0, 0, 0, 0), "10001", 2));
        check("add(List.of(0, 0, 5, 0), \"10001\", 2)", "[0, 0, 5, 0]", () -> add(List.of(0, 0, 5, 0), "10001", 2));
        check("add(List.of(0, 0), \"0000\", 1)", "[4, 0]", () -> add(List.of(0, 0), "0000", 1));
        check("merge(List.of(1, 4, 0), List.of(2, 3, 0))", "[2, 4, 0]", () -> merge(List.of(1, 4, 0), List.of(2, 3, 0)));
        check("estimate(List.of(1, 0, 0, 2), 0.7)", "2.8", () -> estimate(List.of(1, 0, 0, 2), 0.7));
        check("estimate(List.of(3, 2, 4, 2), 0.5)", "11.6", () -> estimate(List.of(3, 2, 4, 2), 0.5));
        check("estimate(List.of(4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3), 0.673)", "113.0", () -> estimate(List.of(4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3), 0.673));
    }
}
