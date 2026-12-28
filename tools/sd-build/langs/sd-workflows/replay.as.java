//== starter
/** The answer: the calls, the new journal and the word for the end. toString writes it as the tests print it. */
record Result(List<String> calls, Map<Integer, String> journal, String end) {
    public String toString() {
        return "(" + calls + ", " + journal.toString().replace("=", ": ") + ", " + end + ")";
    }
}

/** crash is 0 when the worker does not die. */
static Result run(List<String> program, Map<Integer, String> journal, int crash) {
    // your code here
    return new Result(List.of(), new TreeMap<>(journal), "done");
}
//== solution
/** The answer: the calls, the new journal and the word for the end. toString writes it as the tests print it. */
record Result(List<String> calls, Map<Integer, String> journal, String end) {
    public String toString() {
        return "(" + calls + ", " + journal.toString().replace("=", ": ") + ", " + end + ")";
    }
}

/** crash is 0 when the worker does not die. */
static Result run(List<String> program, Map<Integer, String> journal, int crash) {
    List<String> calls = new ArrayList<>();
    Map<Integer, String> notes = new TreeMap<>(journal);
    int nr = 0;
    for (String name : program) {
        nr++;
        if (notes.containsKey(nr)) {
            if (!notes.get(nr).equals(name)) return new Result(calls, notes, "mismatch");
            continue;
        }
        calls.add(name);
        if (nr == crash) return new Result(calls, notes, "dead");
        notes.put(nr, name);
    }
    return new Result(calls, notes, "done");
}
//== tests
run(List.of("a", "b"), Map.of(), 0)
run(List.of("a", "b", "c"), Map.of(), 2)
run(List.of("a", "b", "c"), Map.of(1, "a"), 0)
run(List.of("x", "a", "b"), Map.of(1, "a"), 0)
run(List.of("a", "b"), Map.of(1, "a", 2, "b"), 1)
