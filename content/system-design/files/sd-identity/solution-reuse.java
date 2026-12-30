// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Assignment: Who holds the same refresh token?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-reuse.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<String> replay(List<List<String>> events) {
    Map<String, String> family = new HashMap<>();         // token -> the login it goes back to
    Set<String> used = new HashSet<>(), dead = new HashSet<>();
    List<String> out = new ArrayList<>();
    for (List<String> event : events) {
        String old = event.get(1);
        if (event.get(0).equals("login")) {
            family.put(old, old);
        } else if (!family.containsKey(old)) {
            out.add("unknown");
        } else if (dead.contains(family.get(old))) {
            out.add("dead");
        } else if (used.contains(old)) {
            dead.add(family.get(old));
            out.add("reuse");
        } else {
            used.add(old);
            family.put(event.get(2), family.get(old));
            out.add("ok");
        }
    }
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
        check("replay(List.of(List.of(\"login\", \"a\"), List.of(\"refresh\", \"a\", \"b\"), List.of(\"refresh\", \"b\", \"c\")))", "[ok, ok]", () -> replay(List.of(List.of("login", "a"), List.of("refresh", "a", "b"), List.of("refresh", "b", "c"))));
        check("replay(List.of(List.of(\"login\", \"a\"), List.of(\"refresh\", \"a\", \"b\"), List.of(\"refresh\", \"a\", \"x\"), List.of(\"refresh\", \"b\", \"c\")))", "[ok, reuse, dead]", () -> replay(List.of(List.of("login", "a"), List.of("refresh", "a", "b"), List.of("refresh", "a", "x"), List.of("refresh", "b", "c"))));
        check("replay(List.of(List.of(\"login\", \"a\"), List.of(\"login\", \"k\"), List.of(\"refresh\", \"a\", \"b\"), List.of(\"refresh\", \"a\", \"x\"), List.of(\"refresh\", \"k\", \"l\"), List.of(\"refresh\", \"x\", \"y\")))", "[ok, reuse, ok, unknown]", () -> replay(List.of(List.of("login", "a"), List.of("login", "k"), List.of("refresh", "a", "b"), List.of("refresh", "a", "x"), List.of("refresh", "k", "l"), List.of("refresh", "x", "y"))));
        check("replay(List.of(List.of(\"refresh\", \"z\", \"q\")))", "[unknown]", () -> replay(List.of(List.of("refresh", "z", "q"))));
        check("replay(List.of())", "[]", () -> replay(List.of()));
    }
}
