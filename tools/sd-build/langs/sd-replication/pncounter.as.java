//== starter
// Each map goes from the name of a device to a number. The tests print a state with toString.
record State(Map<String, Integer> plus, Map<String, Integer> minus) {
    public String toString() {
        return List.of(new TreeMap<>(plus), new TreeMap<>(minus)).toString().replace("=", ": ");
    }
}

static State change(State state, String me, int n) {
    // your code here
    return state;
}

static State merge(State a, State b) {
    // your code here
    return a;
}

static int value(State state) {
    // your code here
    return 0;
}

// The last test uses this: it calls change and then returns the old state.
static State oldAfterChange(State state, String me, int n) {
    change(state, me, n);
    return state;
}
//== solution
// Each map goes from the name of a device to a number. The tests print a state with toString.
record State(Map<String, Integer> plus, Map<String, Integer> minus) {
    public String toString() {
        return List.of(new TreeMap<>(plus), new TreeMap<>(minus)).toString().replace("=", ": ");
    }
}

static State change(State state, String me, int n) {
    Map<String, Integer> plus = new TreeMap<>(state.plus()), minus = new TreeMap<>(state.minus());
    if (n > 0) plus.merge(me, n, Integer::sum);
    if (n < 0) minus.merge(me, -n, Integer::sum);
    return new State(plus, minus);
}

static Map<String, Integer> larger(Map<String, Integer> x, Map<String, Integer> y) {
    Map<String, Integer> all = new TreeMap<>(x);
    y.forEach((device, n) -> all.merge(device, n, Math::max));
    return all;
}

static State merge(State a, State b) {
    return new State(larger(a.plus(), b.plus()), larger(a.minus(), b.minus()));
}

static int sum(Map<String, Integer> counts) {
    return counts.values().stream().mapToInt(Integer::intValue).sum();
}

static int value(State state) {
    return sum(state.plus()) - sum(state.minus());
}

// The last test uses this: it calls change and then returns the old state.
static State oldAfterChange(State state, String me, int n) {
    change(state, me, n);
    return state;
}
//== tests
value(change(new State(Map.of(), Map.of()), "a", 5))
value(change(change(new State(Map.of(), Map.of()), "a", 5), "a", -7))
merge(new State(Map.of("a", 5), Map.of()), new State(Map.of("a", 3, "b", 2), Map.of("a", 1)))
value(merge(merge(new State(Map.of("a", 5), Map.of()), new State(Map.of("b", 2), Map.of("b", 1))), new State(Map.of("b", 2), Map.of("b", 1))))
oldAfterChange(new State(new HashMap<>(Map.of("a", 1)), new HashMap<>()), "a", 1)
