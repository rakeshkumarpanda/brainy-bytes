// 2.3 CDNs and the edge
// Assignment: Read the label like an edge server. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-cachecontrol.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int edgeTtl(String header) {
    Map<String, String> words = new HashMap<>();
    for (String part : header.toLowerCase().split(",")) {
        String[] pair = part.trim().split("=");
        words.put(pair[0], pair.length > 1 ? pair[1] : "");
    }
    for (String word : List.of("private", "no-store", "no-cache")) {
        if (words.containsKey(word)) return 0;
    }
    for (String name : List.of("s-maxage", "max-age")) {
        if (words.containsKey(name)) return Integer.parseInt(words.get(name));
    }
    return 0;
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
        check("edgeTtl(\"public, max-age=10, s-maxage=60\")", "60", () -> edgeTtl("public, max-age=10, s-maxage=60"));
        check("edgeTtl(\"Max-Age=300\")", "300", () -> edgeTtl("Max-Age=300"));
        check("edgeTtl(\"private, max-age=600\")", "0", () -> edgeTtl("private, max-age=600"));
        check("edgeTtl(\"max-age=60, no-cache\")", "0", () -> edgeTtl("max-age=60, no-cache"));
        check("edgeTtl(\"\")", "0", () -> edgeTtl(""));
    }
}
