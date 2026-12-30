//== starter
record Result(List<Integer> ids, int compared) {
    @Override public String toString() { return "(" + ids + ", " + compared + ")"; }
}

// the last test uses this: the rows from 0 up to end, without one of them
static Map<Integer, String> numbered(int end, int without) {
    Map<Integer, String> table = new HashMap<>();
    for (int n = 0; n < end; n++) if (n != without) table.put(n, "row " + n);
    return table;
}

static Result differing(Map<Integer, String> old, Map<Integer, String> fresh, int low, int high) {
    // your code here. Objects.equals(a, b) compares two values that may be null
    return new Result(List.of(), 0);
}
//== solution
record Result(List<Integer> ids, int compared) {
    @Override public String toString() { return "(" + ids + ", " + compared + ")"; }
}

// the last test uses this: the rows from 0 up to end, without one of them
static Map<Integer, String> numbered(int end, int without) {
    Map<Integer, String> table = new HashMap<>();
    for (int n = 0; n < end; n++) if (n != without) table.put(n, "row " + n);
    return table;
}

static Result differing(Map<Integer, String> old, Map<Integer, String> fresh, int low, int high) {
    if (IntStream.range(low, high).allMatch(n -> Objects.equals(old.get(n), fresh.get(n)))) {
        return new Result(List.of(), 1);
    }
    if (high - low == 1) return new Result(List.of(low), 1);
    int middle = (low + high) / 2;
    Result left = differing(old, fresh, low, middle);
    Result right = differing(old, fresh, middle, high);
    List<Integer> ids = new ArrayList<>(left.ids());
    ids.addAll(right.ids());
    return new Result(ids, left.compared() + right.compared() + 1);
}
//== tests
differing(Map.of(1, "a"), Map.of(1, "a"), 0, 8)
differing(Map.of(1, "a"), Map.of(1, "b"), 0, 8)
differing(Map.of(), Map.of(5, "x", 6, "y"), 0, 8)
differing(Map.of(3, "a"), Map.of(), 3, 4)
differing(numbered(1024, -1), numbered(1024, 700), 0, 1024)
