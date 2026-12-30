// 2.3 CDNs and the edge
// Assignment: Read the label like an edge server. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-cachecontrol.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int edgeTtl(String header) {
    // your code here
    return -1;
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
