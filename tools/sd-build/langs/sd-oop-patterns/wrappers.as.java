//== starter
static class NoAnswer extends RuntimeException {}         // what the service throws when it fails

// A service is a function that takes a key and returns a value or throws NoAnswer.
static Function<String, String> wrap(Function<String, String> service, List<String> names, List<String> log) {
    // your code here
    return service;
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
//== solution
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
//== tests
trial(List.of("log", "cache", "retry"), 2, List.of("a", "a", "b"))
trial(List.of("cache", "retry", "log"), 2, List.of("a", "a", "b"))
trial(List.of("cache", "log"), 1, List.of("a", "a", "a"))
trial(List.of("retry"), 5, List.of("a", "a"))
