// 3.2 Choosing a data model
// Assignment: The newest messages across buckets. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-newest.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Key(String channel, int bucket) {}
// The result: the messages, newest first, and the number of partitions that were asked. The tests print it with toString.
record Found(List<Integer> messages, int asked) {
    public String toString() {
        return "(" + messages + ", " + asked + ")";
    }
}

static Found newest(Map<Key, List<Integer>> partitions, String channel, int bucket, int n) {
    List<Integer> messages = new ArrayList<>();
    int asked = 0;
    for (; bucket >= 0 && messages.size() < n; bucket--) {
        List<Integer> rows = partitions.getOrDefault(new Key(channel, bucket), List.of());
        asked++;
        for (int i = rows.size() - 1; i >= 0 && messages.size() < n; i--) messages.add(rows.get(i));
    }
    return new Found(messages, asked);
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
        check("newest(Map.of(new Key(\"a\", 2), List.of(21, 22), new Key(\"a\", 1), List.of(11, 12, 13)), \"a\", 2, 3)", "([22, 21, 13], 2)", () -> newest(Map.of(new Key("a", 2), List.of(21, 22), new Key("a", 1), List.of(11, 12, 13)), "a", 2, 3));
        check("newest(Map.of(new Key(\"a\", 2), List.of(21, 22, 23)), \"a\", 2, 2)", "([23, 22], 1)", () -> newest(Map.of(new Key("a", 2), List.of(21, 22, 23)), "a", 2, 2));
        check("newest(Map.of(new Key(\"a\", 0), List.of(1)), \"a\", 3, 5)", "([1], 4)", () -> newest(Map.of(new Key("a", 0), List.of(1)), "a", 3, 5));
        check("newest(Map.of(new Key(\"b\", 1), List.of(5)), \"a\", 1, 1)", "([], 2)", () -> newest(Map.of(new Key("b", 1), List.of(5)), "a", 1, 1));
    }
}
