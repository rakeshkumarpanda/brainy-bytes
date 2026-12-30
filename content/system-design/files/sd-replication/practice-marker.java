// 3.5 Replication
// Assignment: A reader that never goes back. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-marker.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Server(String name, int lsn, int lagMs) {}
record Event(String kind, int lsn) {}       // kind is "write" or "read". A read has the lsn 0, do not use it.

static String choose(int marker, List<Server> copies, Server primary) {
    // your code here
    return primary.name();
}

static List<String> session(List<Event> events, List<Server> copies, Server primary) {
    // your code here
    return List.of();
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
        check("choose(100, List.of(new Server(\"a\", 90, 1), new Server(\"b\", 120, 5)), new Server(\"p\", 130, 2))", "b", () -> choose(100, List.of(new Server("a", 90, 1), new Server("b", 120, 5)), new Server("p", 130, 2)));
        check("choose(125, List.of(new Server(\"a\", 90, 1), new Server(\"b\", 120, 5)), new Server(\"p\", 130, 2))", "p", () -> choose(125, List.of(new Server("a", 90, 1), new Server("b", 120, 5)), new Server("p", 130, 2)));
        check("choose(0, List.of(new Server(\"a\", 90, 5), new Server(\"b\", 120, 5)), new Server(\"p\", 130, 2))", "a", () -> choose(0, List.of(new Server("a", 90, 5), new Server("b", 120, 5)), new Server("p", 130, 2)));
        check("session(List.of(new Event(\"read\", 0), new Event(\"write\", 110), new Event(\"read\", 0), new Event(\"write\", 130), new Event(\"read\", 0)), List.of(new Server(\"a\", 90, 1), new Server(\"b\", 120, 5)), new Server(\"p\", 130, 2))", "[a, b, p]", () -> session(List.of(new Event("read", 0), new Event("write", 110), new Event("read", 0), new Event("write", 130), new Event("read", 0)), List.of(new Server("a", 90, 1), new Server("b", 120, 5)), new Server("p", 130, 2)));
        check("session(List.of(new Event(\"write\", 100), new Event(\"read\", 0), new Event(\"read\", 0)), List.of(new Server(\"a\", 99, 1), new Server(\"b\", 120, 9), new Server(\"c\", 100, 9)), new Server(\"p\", 130, 2))", "[b, b]", () -> session(List.of(new Event("write", 100), new Event("read", 0), new Event("read", 0)), List.of(new Server("a", 99, 1), new Server("b", 120, 9), new Server("c", 100, 9)), new Server("p", 130, 2)));
    }
}
