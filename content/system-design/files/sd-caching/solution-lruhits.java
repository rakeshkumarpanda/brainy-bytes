// 2.2 Caching patterns and failures
// Assignment: Replay a day through LRU. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-lruhits.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int lruHits(List<String> reads, int size) {
    if (size == 0) return 0;
    LinkedHashMap<String, Boolean> cache = new LinkedHashMap<>(16, 0.75f, true);   // true: keep the order of use
    int hits = 0;
    for (String key : reads) {
        if (cache.get(key) != null) {
            hits++;                                     // get() has moved the key to the back
        } else {
            if (cache.size() == size) cache.remove(cache.keySet().iterator().next());
            cache.put(key, true);
        }
    }
    return hits;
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
        check("lruHits(List.of(\"ABCADEA\".split(\"\")), 3)", "2", () -> lruHits(List.of("ABCADEA".split("")), 3));
        check("lruHits(List.of(\"AABABCDABEFAB\".split(\"\")), 3)", "3", () -> lruHits(List.of("AABABCDABEFAB".split("")), 3));
        check("lruHits(List.of(\"ABAB\".split(\"\")), 1)", "0", () -> lruHits(List.of("ABAB".split("")), 1));
        check("lruHits(List.of(\"AAAA\".split(\"\")), 0)", "0", () -> lruHits(List.of("AAAA".split("")), 0));
    }
}
