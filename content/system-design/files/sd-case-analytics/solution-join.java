// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Assignment: Join what many servers report. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-join.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Part(int count, int sum, int max, List<Integer> boxes) {}

record Result(double average, int largest, int p95) {
    public String toString() { return "(" + average + ", " + largest + ", " + p95 + ")"; }
}

static Result join(List<Part> parts) {
    int[] edges = {10, 50, 100, 500, 1000}, boxes = new int[5];
    int count = 0, largest = 0;
    double sum = 0;
    for (Part part : parts) {
        count += part.count();
        sum += part.sum();
        largest = Math.max(largest, part.max());
        for (int i = 0; i < boxes.length; i++) boxes[i] += part.boxes().get(i);
    }
    int box = 0;
    while (boxes[box] * 100 < 95 * count) box++;
    return new Result(Math.round(sum / count * 10) / 10.0, largest, edges[box]);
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
        check("join(List.of(new Part(900, 36000, 90, List.of(0, 800, 900, 900, 900)), new Part(100, 24000, 700, List.of(0, 0, 0, 90, 100))))", "(60.0, 700, 500)", () -> join(List.of(new Part(900, 36000, 90, List.of(0, 800, 900, 900, 900)), new Part(100, 24000, 700, List.of(0, 0, 0, 90, 100)))));
        check("join(List.of(new Part(10, 50, 9, List.of(10, 10, 10, 10, 10))))", "(5.0, 9, 10)", () -> join(List.of(new Part(10, 50, 9, List.of(10, 10, 10, 10, 10)))));
        check("join(List.of(new Part(0, 0, 0, List.of(0, 0, 0, 0, 0)), new Part(4, 1000, 400, List.of(0, 1, 2, 4, 4))))", "(250.0, 400, 500)", () -> join(List.of(new Part(0, 0, 0, List.of(0, 0, 0, 0, 0)), new Part(4, 1000, 400, List.of(0, 1, 2, 4, 4)))));
    }
}
