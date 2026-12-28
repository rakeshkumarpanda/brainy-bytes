// 8.6 Design ticket booking and flash sales
// Assignment: Who still has a chance. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-line.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Answer(boolean chance, int minutes) {
    @Override public String toString() { return "(" + chance + ", " + minutes + ")"; }
}

static Answer line(int tickets, double basket, double share, int number, int perMinute) {
    double last = tickets / basket / share;
    if (number > last) return new Answer(false, 0);
    return new Answer(true, Math.ceilDiv(number, perMinute));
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
        check("line(60000, 2.5, 0.6, 5120, 3000)", "(true, 2)", () -> line(60000, 2.5, 0.6, 5120, 3000));
        check("line(60000, 2.5, 0.6, 40001, 3000)", "(false, 0)", () -> line(60000, 2.5, 0.6, 40001, 3000));
        check("line(100, 1, 0.5, 200, 50)", "(true, 4)", () -> line(100, 1, 0.5, 200, 50));
        check("line(100, 1, 0.5, 201, 50)", "(false, 0)", () -> line(100, 1, 0.5, 201, 50));
    }
}
