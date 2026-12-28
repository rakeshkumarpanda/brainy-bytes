//== starter
record Transfer(String source, String target, int amount) {}

// The result: the final accounts, and true or false for every transaction. The tests print it with toString.
record Result(Map<String, Integer> accounts, List<Boolean> done) {
    public String toString() {
        return "(" + new TreeMap<>(accounts).toString().replace("=", ": ") + ", " + done + ")";
    }
}

static Result runBatch(Map<String, Integer> accounts, List<List<Transfer>> transactions) {
    // your code here
    return new Result(accounts, List.of());
}
//== solution
record Transfer(String source, String target, int amount) {}

// The result: the final accounts, and true or false for every transaction. The tests print it with toString.
record Result(Map<String, Integer> accounts, List<Boolean> done) {
    public String toString() {
        return "(" + new TreeMap<>(accounts).toString().replace("=", ": ") + ", " + done + ")";
    }
}

static Result runBatch(Map<String, Integer> accounts, List<List<Transfer>> transactions) {
    Map<String, Integer> state = new HashMap<>(accounts);
    List<Boolean> done = new ArrayList<>();
    for (List<Transfer> transfers : transactions) {
        Map<String, Integer> draft = new HashMap<>(state);
        boolean ok = true;
        for (Transfer t : transfers) {
            if (!draft.containsKey(t.source()) || !draft.containsKey(t.target()) || draft.get(t.source()) < t.amount()) {
                ok = false;
                break;
            }
            draft.put(t.source(), draft.get(t.source()) - t.amount());
            draft.put(t.target(), draft.get(t.target()) + t.amount());
        }
        if (ok) state = draft;
        done.add(ok);
    }
    return new Result(state, done);
}
//== tests
runBatch(Map.of("a", 100, "b", 0), List.of(List.of(new Transfer("a", "b", 60)), List.of(new Transfer("a", "b", 60))))
runBatch(Map.of("a", 100, "b", 0, "c", 0), List.of(List.of(new Transfer("a", "b", 50), new Transfer("b", "c", 70)), List.of(new Transfer("a", "c", 10))))
runBatch(Map.of("a", 5), List.of(List.of(new Transfer("a", "x", 1))))
runBatch(Map.of("a", 5), List.of())
