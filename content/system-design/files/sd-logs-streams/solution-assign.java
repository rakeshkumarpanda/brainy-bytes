// 5.1 Logs, Kafka and brokers
// Assignment: Deal out the partitions, and move as few as possible. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-assign.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static Map<String, List<Integer>> rebalance(Map<String, List<Integer>> old, List<String> members, int partitions) {
    int base = partitions / members.size(), extra = partitions % members.size();
    List<Integer> free = new ArrayList<>();
    for (int p = 0; p < partitions; p++) free.add(p);
    Map<String, List<Integer>> plan = new TreeMap<>();
    for (int i = 0; i < members.size(); i++) {               // first everybody keeps what fits
        List<Integer> mine = new ArrayList<>(old.getOrDefault(members.get(i), List.of()));
        Collections.sort(mine);
        int count = base + (i < extra ? 1 : 0);
        while (mine.size() > count) mine.remove(mine.size() - 1);
        free.removeAll(mine);
        plan.put(members.get(i), mine);
    }
    for (int i = 0; i < members.size(); i++) {               // and then the free ones are dealt out
        List<Integer> mine = plan.get(members.get(i));
        int count = base + (i < extra ? 1 : 0);
        while (mine.size() < count) mine.add(free.remove(0));
        Collections.sort(mine);
    }
    return plan;
}

/** Writes {a=[0, 1]} as {a: [0, 1]}. */
static String show(Map<String, List<Integer>> plan) {
    return plan.toString().replace("=", ": ");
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
        check("show(rebalance(Map.of(), List.of(\"a\"), 4))", "{a: [0, 1, 2, 3]}", () -> show(rebalance(Map.of(), List.of("a"), 4)));
        check("show(rebalance(Map.of(\"a\", List.of(0, 1, 2, 3)), List.of(\"a\", \"b\"), 4))", "{a: [0, 1], b: [2, 3]}", () -> show(rebalance(Map.of("a", List.of(0, 1, 2, 3)), List.of("a", "b"), 4)));
        check("show(rebalance(Map.of(\"a\", List.of(0, 1), \"b\", List.of(2, 3)), List.of(\"b\"), 4))", "{b: [0, 1, 2, 3]}", () -> show(rebalance(Map.of("a", List.of(0, 1), "b", List.of(2, 3)), List.of("b"), 4)));
        check("show(rebalance(Map.of(\"a\", List.of(0, 1), \"b\", List.of(2, 3)), List.of(\"a\", \"b\", \"c\"), 4))", "{a: [0, 1], b: [2], c: [3]}", () -> show(rebalance(Map.of("a", List.of(0, 1), "b", List.of(2, 3)), List.of("a", "b", "c"), 4)));
        check("show(rebalance(Map.of(\"a\", List.of(0), \"b\", List.of(1)), List.of(\"a\", \"b\", \"c\"), 2))", "{a: [0], b: [1], c: []}", () -> show(rebalance(Map.of("a", List.of(0), "b", List.of(1)), List.of("a", "b", "c"), 2)));
        check("show(rebalance(Map.of(\"a\", List.of(0, 3), \"b\", List.of(1, 4), \"c\", List.of(2, 5)), List.of(\"a\", \"c\"), 6))", "{a: [0, 1, 3], c: [2, 4, 5]}", () -> show(rebalance(Map.of("a", List.of(0, 3), "b", List.of(1, 4), "c", List.of(2, 5)), List.of("a", "c"), 6)));
    }
}
