// 2.6 Rate limiting and load shedding
// Assignment: Refuse the least important first. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-shedding.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Request(int level, int cost) {}      // level is the class of the task, because class is a word of Java itself

static List<Integer> shed(List<Request> requests, int capacity) {
    List<Integer> order = new ArrayList<>();
    for (int i = 0; i < requests.size(); i++) order.add(i);
    order.sort(Comparator.comparingInt(i -> requests.get(i).level()));
    List<Integer> taken = new ArrayList<>();
    for (int i : order) {
        int cost = requests.get(i).cost();
        if (cost <= capacity) {
            capacity -= cost;
            taken.add(i);
        }
    }
    Collections.sort(taken);
    return taken;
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
        check("shed(List.of(new Request(1, 1), new Request(0, 1), new Request(2, 1), new Request(0, 1)), 3)", "[0, 1, 3]", () -> shed(List.of(new Request(1, 1), new Request(0, 1), new Request(2, 1), new Request(0, 1)), 3));
        check("shed(List.of(new Request(2, 5), new Request(1, 5), new Request(0, 5)), 10)", "[1, 2]", () -> shed(List.of(new Request(2, 5), new Request(1, 5), new Request(0, 5)), 10));
        check("shed(List.of(new Request(0, 8), new Request(0, 5), new Request(1, 2)), 10)", "[0, 2]", () -> shed(List.of(new Request(0, 8), new Request(0, 5), new Request(1, 2)), 10));
        check("shed(List.of(new Request(0, 1)), 0)", "[]", () -> shed(List.of(new Request(0, 1)), 0));
        check("shed(List.of(), 5)", "[]", () -> shed(List.of(), 5));
    }
}
