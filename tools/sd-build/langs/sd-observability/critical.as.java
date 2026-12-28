//== starter
// The first span has no parent, so its parent is null.
record Span(String id, String parent, int start, int end) {}

static Span span(String id, String parent, int start, int end) {
    return new Span(id, parent, start, end);
}

static Map<String, Integer> selfTimes(List<Span> spans) {
    // A LinkedHashMap keeps the order in which you put things into it, and the tests want the order of the spans.
    return new LinkedHashMap<>(Map.of("nobody", 0));
}

// writes the times as text for the tests
static String show(Map<String, Integer> own) {
    return own.toString().replace("=", ": ");
}
//== solution
// The first span has no parent, so its parent is null.
record Span(String id, String parent, int start, int end) {}

static Span span(String id, String parent, int start, int end) {
    return new Span(id, parent, start, end);
}

static Map<String, Integer> selfTimes(List<Span> spans) {
    var own = new LinkedHashMap<String, Integer>();
    for (Span s : spans) own.put(s.id(), s.end() - s.start());
    for (Span s : spans) {
        if (s.parent() != null) own.merge(s.parent(), s.start() - s.end(), Integer::sum);
    }
    return own;
}

// writes the times as text for the tests
static String show(Map<String, Integer> own) {
    return own.toString().replace("=", ": ");
}
//== tests
show(selfTimes(List.of(span("a", null, 0, 100))))
show(selfTimes(List.of(span("a", null, 0, 100), span("b", "a", 20, 80))))
show(selfTimes(List.of(span("g", null, 0, 260), span("o", "g", 20, 250), span("s", "o", 50, 90), span("p", "o", 90, 250))))
show(selfTimes(List.of()))
