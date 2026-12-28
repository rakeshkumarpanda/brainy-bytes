// 6.9 Testing distributed systems
// Assignment: Make the finding small. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-shrink.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Integer> shrink(List<Integer> numbers, Predicate<List<Integer>> fails) {
    List<Integer> now = numbers;
    int i = 0;
    while (i < now.size()) {
        List<Integer> shorter = new ArrayList<>(now);
        shorter.remove(i);
        if (fails.test(shorter)) now = shorter;
        else i++;
    }
    return now;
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
        check("shrink(List.of(17, 4, 23, 9, 4, 12), l -> l.size() != new HashSet<>(l).size())", "[4, 4]", () -> shrink(List.of(17, 4, 23, 9, 4, 12), l -> l.size() != new HashSet<>(l).size()));
        check("shrink(List.of(1, 30, 2, 40), l -> l.stream().anyMatch(x -> x > 20))", "[40]", () -> shrink(List.of(1, 30, 2, 40), l -> l.stream().anyMatch(x -> x > 20)));
        check("shrink(List.of(5, 6), l -> l.stream().mapToInt(x -> x).sum() == 11)", "[5, 6]", () -> shrink(List.of(5, 6), l -> l.stream().mapToInt(x -> x).sum() == 11));
        check("shrink(List.of(1, 2, 3), l -> true)", "[]", () -> shrink(List.of(1, 2, 3), l -> true));
    }
}
