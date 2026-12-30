// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Assignment: How long does the right survive?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-window.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// push and cache are null if the service has none
record Service(int exp, Integer push, Cache cache) {}
record Cache(int askedAt, int seconds) {}
record Window(int seconds, String name) {
    @Override public String toString() { return "(" + seconds + ", " + name + ")"; }
}

static List<Window> windows(Map<String, Service> services, int revokedAt) {
    List<Window> out = new ArrayList<>();
    for (String name : services.keySet()) {
        Service s = services.get(name);
        int end = s.exp();
        if (s.push() != null) end = Math.min(end, s.push());
        if (s.cache() != null) {
            Cache c = s.cache();
            end = Math.min(end, c.askedAt() >= revokedAt ? revokedAt : c.askedAt() + c.seconds());
        }
        out.add(new Window(Math.max(0, end - revokedAt), name));
    }
    out.sort((a, b) -> a.seconds() != b.seconds() ? b.seconds() - a.seconds() : a.name().compareTo(b.name()));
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
        check("windows(Map.of(\"orders\", new Service(600, null, null), \"mail\", new Service(600, 102, null)), 100)", "[(500, orders), (2, mail)]", () -> windows(Map.of("orders", new Service(600, null, null), "mail", new Service(600, 102, null)), 100));
        check("windows(Map.of(\"a\", new Service(600, null, new Cache(90, 30)), \"b\", new Service(110, null, new Cache(90, 30))), 100)", "[(20, a), (10, b)]", () -> windows(Map.of("a", new Service(600, null, new Cache(90, 30)), "b", new Service(110, null, new Cache(90, 30))), 100));
        check("windows(Map.of(\"a\", new Service(600, null, new Cache(100, 30)), \"b\", new Service(50, null, null)), 100)", "[(0, a), (0, b)]", () -> windows(Map.of("a", new Service(600, null, new Cache(100, 30)), "b", new Service(50, null, null)), 100));
        check("windows(Map.of(\"a\", new Service(600, null, new Cache(20, 30))), 100)", "[(0, a)]", () -> windows(Map.of("a", new Service(600, null, new Cache(20, 30))), 100));
        check("windows(Map.of(), 5)", "[]", () -> windows(Map.of(), 5));
    }
}
