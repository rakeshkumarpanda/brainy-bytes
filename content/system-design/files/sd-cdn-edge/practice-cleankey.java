// 2.3 CDNs and the edge
// Assignment: Build a clean cache key. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-cleankey.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Param(String name, String value) {}

static String cacheKey(String path, List<Param> params, String language, List<String> allowed) {
    // your code here
    return "";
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
        check("cacheKey(\"/shoes\", List.of(new Param(\"size\", \"42\"), new Param(\"utm\", \"mail\"), new Param(\"color\", \"red\")), \"de-AT,de\", List.of(\"size\", \"color\"))", "/shoes?color=red&size=42|de", () -> cacheKey("/shoes", List.of(new Param("size", "42"), new Param("utm", "mail"), new Param("color", "red")), "de-AT,de", List.of("size", "color")));
        check("cacheKey(\"/shoes\", List.of(new Param(\"utm\", \"x\")), \"EN-us\", List.of(\"size\"))", "/shoes|en", () -> cacheKey("/shoes", List.of(new Param("utm", "x")), "EN-us", List.of("size")));
        check("cacheKey(\"/\", List.of(), \"ja\", List.of())", "/|en", () -> cacheKey("/", List.of(), "ja", List.of()));
    }
}
