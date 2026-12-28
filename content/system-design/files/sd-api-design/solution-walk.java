// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Assignment: Walk through pages that have ties. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-walk.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Row(int second, int id) {
    public String toString() {
        return "(" + second + ", " + id + ")";
    }
}
// The result: the rows of this page and the cursor for the next one, or null if nothing follows. The tests print it with toString.
record Page(List<Row> rows, Row next) {
    public String toString() {
        return "(" + rows + ", " + next + ")";
    }
}

static Page page(List<Row> rows, int size, Row cursor) {
    Comparator<Row> order = Comparator.comparing(Row::second).thenComparing(Row::id);      // first the second, then the id
    List<Row> behind = new ArrayList<>();
    for (Row row : rows) {
        if (cursor == null || order.compare(row, cursor) < 0) behind.add(row);
    }
    behind.sort(order.reversed());
    if (behind.size() <= size) return new Page(behind, null);
    List<Row> some = behind.subList(0, size);
    return new Page(some, some.get(size - 1));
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
        check("page(List.of(new Row(5, 7), new Row(5, 6), new Row(5, 5), new Row(4, 4)), 2, null)", "([(5, 7), (5, 6)], (5, 6))", () -> page(List.of(new Row(5, 7), new Row(5, 6), new Row(5, 5), new Row(4, 4)), 2, null));
        check("page(List.of(new Row(5, 7), new Row(5, 6), new Row(5, 5), new Row(4, 4)), 2, new Row(5, 6))", "([(5, 5), (4, 4)], null)", () -> page(List.of(new Row(5, 7), new Row(5, 6), new Row(5, 5), new Row(4, 4)), 2, new Row(5, 6)));
        check("page(List.of(new Row(4, 4), new Row(5, 5), new Row(9, 8), new Row(5, 6), new Row(5, 7)), 2, new Row(5, 6))", "([(5, 5), (4, 4)], null)", () -> page(List.of(new Row(4, 4), new Row(5, 5), new Row(9, 8), new Row(5, 6), new Row(5, 7)), 2, new Row(5, 6)));
        check("page(List.of(new Row(1, 1), new Row(2, 2), new Row(3, 3)), 2, null)", "([(3, 3), (2, 2)], (2, 2))", () -> page(List.of(new Row(1, 1), new Row(2, 2), new Row(3, 3)), 2, null));
        check("page(List.of(new Row(1, 1)), 3, new Row(1, 1))", "([], null)", () -> page(List.of(new Row(1, 1)), 3, new Row(1, 1)));
        check("page(List.of(), 3, null)", "([], null)", () -> page(List.of(), 3, null));
    }
}
