// 8.8 Design video streaming and file sync
// Assignment: A player that never stands still if it can. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-player.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// a pair of the chosen sizes and the time that the film stood still
record Result(List<Double> chosen, double still) {
    public String toString() { return "(" + chosen + ", " + still + ")"; }
}

static Result player(double[] line, double[] sizes) {
    List<Double> chosen = new ArrayList<>();
    double still = 0, buffer = 0;
    double smallest = Arrays.stream(sizes).min().getAsDouble();
    for (int n = 0; n < line.length; n++) {
        double size = smallest;
        for (double s : sizes) {
            if (n > 0 && s <= 0.8 * line[n - 1]) size = Math.max(size, s);
        }
        chosen.add(size);
        if (n > 0) {
            double load = 4 * size / line[n];
            still += Math.max(0, load - buffer);
            buffer = Math.max(0, buffer - load);
        }
        buffer += 4;
    }
    return new Result(chosen, Math.round(still * 10) / 10.0);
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
        check("player(new double[] {7, 7, 1}, new double[] {1, 2.5, 5})", "([1.0, 5.0, 5.0], 14.9)", () -> player(new double[] {7, 7, 1}, new double[] {1, 2.5, 5}));
        check("player(new double[] {5, 5, 2, 1}, new double[] {1, 2.5, 5})", "([1.0, 2.5, 2.5, 1.0], 0.0)", () -> player(new double[] {5, 5, 2, 1}, new double[] {1, 2.5, 5}));
        check("player(new double[] {1, 1, 1}, new double[] {2, 4})", "([2.0, 2.0, 2.0], 8.0)", () -> player(new double[] {1, 1, 1}, new double[] {2, 4}));
    }
}
