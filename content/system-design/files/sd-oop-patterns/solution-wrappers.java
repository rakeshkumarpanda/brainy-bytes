// 8.13 Object oriented design and patterns
// Assignment: Put the wrappers on in the given order. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-wrappers.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static class NoAnswer extends RuntimeException {}         // what the service throws when it fails

static Function<String, String> withLog(Function<String, String> inner, List<String> log) {
    return key -> {
        log.add(key);
        return inner.apply(key);
    };
}

static Function<String, String> withCache(Function<String, String> inner) {
    Map<String, String> kept = new HashMap<>();
    return key -> {
        if (!kept.containsKey(key)) kept.put(key, inner.apply(key));
        return kept.get(key);
    };
}

static Function<String, String> withRetry(Function<String, String> inner) {
    return key -> {
        for (int n = 1; n < 3; n++) {
            try {
                return inner.apply(key);
            } catch (NoAnswer e) {
                // try again
            }
        }
        return inner.apply(key);                          // the last try, its error goes through
    };
}

// A service is a function that takes a key and returns a value or throws NoAnswer.
static Function<String, String> wrap(Function<String, String> service, List<String> names, List<String> log) {
    Function<String, String> f = service;
    for (int i = names.size() - 1; i >= 0; i--) {         // begin with the innermost wrapper
        f = switch (names.get(i)) {
            case "log" -> withLog(f, log);
            case "cache" -> withCache(f);
            default -> withRetry(f);
        };
    }
    return f;
}

static List<Object> trial(List<String> names, int failures, List<String> keys) {
    int[] calls = {0};
    List<String> log = new ArrayList<>();
    Function<String, String> service = key -> {
        calls[0]++;
        if (calls[0] <= failures) throw new NoAnswer();
        return key.toUpperCase();
    };
    Function<String, String> f = wrap(service, names, log);
    List<String> answers = new ArrayList<>();
    for (String key : keys) {
        try {
            answers.add(f.apply(key));
        } catch (NoAnswer e) {
            answers.add("error");
        }
    }
    return List.of(answers, log, calls[0]);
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
        check("trial(List.of(\"log\", \"cache\", \"retry\"), 2, List.of(\"a\", \"a\", \"b\"))", "[[A, A, B], [a, a, b], 4]", () -> trial(List.of("log", "cache", "retry"), 2, List.of("a", "a", "b")));
        check("trial(List.of(\"cache\", \"retry\", \"log\"), 2, List.of(\"a\", \"a\", \"b\"))", "[[A, A, B], [a, a, a, b], 4]", () -> trial(List.of("cache", "retry", "log"), 2, List.of("a", "a", "b")));
        check("trial(List.of(\"cache\", \"log\"), 1, List.of(\"a\", \"a\", \"a\"))", "[[error, A, A], [a, a], 2]", () -> trial(List.of("cache", "log"), 1, List.of("a", "a", "a")));
        check("trial(List.of(\"retry\"), 5, List.of(\"a\", \"a\"))", "[[error, A], [], 6]", () -> trial(List.of("retry"), 5, List.of("a", "a")));
    }
}
