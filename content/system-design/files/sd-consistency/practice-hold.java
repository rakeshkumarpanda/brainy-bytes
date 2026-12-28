// 4.3 Consistency: what readers may expect
// Assignment: A copy that waits for reasons. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-hold.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Message(String writer, int number, Map<String, Integer> seen) {}

static List<List<Object>> deliver(List<Message> messages) {
    List<List<Object>> out = new ArrayList<>();
    // your code here. Add each shown message as List.of(writer, number)
    for (Message m : messages) out.add(List.of(m.writer(), m.number()));
    return out;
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
        check("deliver(List.of(new Message(\"asha\", 1, Map.of()), new Message(\"bilal\", 1, Map.of(\"asha\", 2)), new Message(\"asha\", 2, Map.of())))", "[[asha, 1], [asha, 2], [bilal, 1]]", () -> deliver(List.of(new Message("asha", 1, Map.of()), new Message("bilal", 1, Map.of("asha", 2)), new Message("asha", 2, Map.of()))));
        check("deliver(List.of(new Message(\"asha\", 2, Map.of()), new Message(\"chen\", 1, Map.of()), new Message(\"asha\", 1, Map.of())))", "[[chen, 1], [asha, 1], [asha, 2]]", () -> deliver(List.of(new Message("asha", 2, Map.of()), new Message("chen", 1, Map.of()), new Message("asha", 1, Map.of()))));
        check("deliver(List.of(new Message(\"asha\", 1, Map.of()), new Message(\"asha\", 1, Map.of()), new Message(\"asha\", 2, Map.of())))", "[[asha, 1], [asha, 2]]", () -> deliver(List.of(new Message("asha", 1, Map.of()), new Message("asha", 1, Map.of()), new Message("asha", 2, Map.of()))));
        check("deliver(List.of(new Message(\"c\", 1, Map.of(\"b\", 1)), new Message(\"b\", 1, Map.of(\"a\", 1)), new Message(\"a\", 1, Map.of())))", "[[a, 1], [b, 1], [c, 1]]", () -> deliver(List.of(new Message("c", 1, Map.of("b", 1)), new Message("b", 1, Map.of("a", 1)), new Message("a", 1, Map.of()))));
        check("deliver(List.of(new Message(\"a\", 2, Map.of()), new Message(\"b\", 1, Map.of(\"a\", 2))))", "[]", () -> deliver(List.of(new Message("a", 2, Map.of()), new Message("b", 1, Map.of("a", 2)))));
    }
}
