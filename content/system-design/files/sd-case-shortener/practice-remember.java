// 8.1 URL shortener and pastebin
// Assignment: May the browser remember it?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-remember.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// null means no limit, so the result is an Integer and not an int
static Integer keep(int status, String cacheControl) {
    // your code here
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
        check("keep(301, \"\")", "null", () -> keep(301, ""));
        check("keep(302, \"\")", "0", () -> keep(302, ""));
        check("keep(302, \"private, max-age=90\")", "90", () -> keep(302, "private, max-age=90"));
        check("keep(301, \"no-store\")", "0", () -> keep(301, "no-store"));
        check("keep(308, \"max-age=0\")", "0", () -> keep(308, "max-age=0"));
        check("keep(301, \"Public, Max-Age=60\")", "60", () -> keep(301, "Public, Max-Age=60"));
    }
}
