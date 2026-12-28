//== starter
record Result(List<Integer> shown, int have, List<Integer> missing) {
    @Override public String toString() { return "(" + shown + ", " + have + ", " + missing + ")"; }
}

static Result receive(int have, List<Integer> incoming) {
    // your code here
    return new Result(List.of(), -1, List.of());
}
//== solution
record Result(List<Integer> shown, int have, List<Integer> missing) {
    @Override public String toString() { return "(" + shown + ", " + have + ", " + missing + ")"; }
}

static Result receive(int have, List<Integer> incoming) {
    TreeSet<Integer> waiting = new TreeSet<>();
    List<Integer> shown = new ArrayList<>();
    for (int n : incoming) {
        if (n > have) waiting.add(n);               // a set keeps a double only once
        while (waiting.remove(have + 1)) {          // true if the next number was there
            have++;
            shown.add(have);
        }
    }
    List<Integer> missing = new ArrayList<>();
    int top = waiting.isEmpty() ? have : waiting.last();
    for (int n = have + 1; n < top; n++) {
        if (!waiting.contains(n)) missing.add(n);
    }
    return new Result(shown, have, missing);
}
//== tests
receive(50, List.of(51, 52, 53))
receive(50, List.of(52, 51, 52, 54))
receive(50, List.of(49, 50))
receive(0, List.of(3, 2, 5))
receive(0, List.of(3, 2, 1))
