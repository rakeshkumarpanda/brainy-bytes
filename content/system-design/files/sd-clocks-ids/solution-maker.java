// 4.2 Time, order and unique ids
// Assignment: An id maker for a clock that goes back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-maker.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// Long and not long, because an entry can be null.
static List<Long> makeIds(List<Integer> times, int machine, int patience) {
    long last = -1;
    int counter = 0;
    List<Long> out = new ArrayList<>();
    for (int now : times) {
        if (last - now > patience) {
            out.add(null);
            continue;
        }
        if (now > last) {
            last = now;
            counter = 0;
        } else {
            counter++;
            if (counter == 16) {
                last++;
                counter = 0;
            }
        }
        out.add(last * 1024 + machine * 16 + counter);
    }
    return out;
}

static List<Long> lastThree(List<Long> ids) {
    return ids.subList(Math.max(0, ids.size() - 3), ids.size());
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
        check("makeIds(List.of(5, 5, 6), 3, 0)", "[5168, 5169, 6192]", () -> makeIds(List.of(5, 5, 6), 3, 0));
        check("makeIds(List.of(10, 8, 10), 0, 5)", "[10240, 10241, 10242]", () -> makeIds(List.of(10, 8, 10), 0, 5));
        check("makeIds(List.of(10, 2, 11), 0, 5)", "[10240, null, 11264]", () -> makeIds(List.of(10, 2, 11), 0, 5));
        check("lastThree(makeIds(Collections.nCopies(18, 1), 1, 1))", "[1055, 2064, 2065]", () -> lastThree(makeIds(Collections.nCopies(18, 1), 1, 1)));
        check("new HashSet<>(makeIds(Collections.nCopies(100, 1), 1, 99)).size()", "100", () -> new HashSet<>(makeIds(Collections.nCopies(100, 1), 1, 99)).size());
    }
}
