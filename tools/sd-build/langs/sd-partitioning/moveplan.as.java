//== starter
// One line of the table. The table is a list, because its order counts.
record Machine(String name, List<Integer> boxes) {}

record Move(int box, String from, String to) {
    public String toString() {
        return "(" + box + ", " + from + ", " + to + ")";
    }
}

static List<Move> plan(List<Machine> table, List<String> machines) {
    // your code here
    return List.of();
}

// The table of the last test: eight machines with 15 boxes each.
static List<Machine> eight() {
    List<Machine> table = new ArrayList<>();
    for (int i = 0; i < 8; i++) table.add(new Machine("abcdefgh".substring(i, i + 1), IntStream.range(i * 15, i * 15 + 15).boxed().toList()));
    return table;
}
//== solution
// One line of the table. The table is a list, because its order counts.
record Machine(String name, List<Integer> boxes) {}

record Move(int box, String from, String to) {
    public String toString() {
        return "(" + box + ", " + from + ", " + to + ")";
    }
}

static List<Move> plan(List<Machine> table, List<String> machines) {
    Map<String, Integer> have = new HashMap<>(), target = new HashMap<>();
    int total = 0;
    for (Machine m : table) {
        have.put(m.name(), m.boxes().size());
        total += m.boxes().size();
    }
    int base = total / machines.size(), extra = total % machines.size();
    List<String> byLoad = new ArrayList<>(machines);
    byLoad.sort(Comparator.comparing(m -> -have.getOrDefault(m, 0)));       // sort keeps the order of equal ones
    for (int i = 0; i < byLoad.size(); i++) target.put(byLoad.get(i), i < extra ? base + 1 : base);

    record Spare(int box, String from) {}
    Deque<Spare> spare = new ArrayDeque<>();
    for (Machine m : table) {
        for (int i = m.boxes().size() - 1; i >= target.getOrDefault(m.name(), 0); i--) {
            spare.add(new Spare(m.boxes().get(i), m.name()));
        }
    }
    List<Move> moves = new ArrayList<>();
    for (String m : machines) {
        for (int missing = target.get(m) - have.getOrDefault(m, 0); missing > 0; missing--) {
            Spare next = spare.removeFirst();
            moves.add(new Move(next.box(), next.from(), m));
        }
    }
    return moves;
}

// The table of the last test: eight machines with 15 boxes each.
static List<Machine> eight() {
    List<Machine> table = new ArrayList<>();
    for (int i = 0; i < 8; i++) table.add(new Machine("abcdefgh".substring(i, i + 1), IntStream.range(i * 15, i * 15 + 15).boxed().toList()));
    return table;
}
//== tests
plan(List.of(new Machine("a", List.of(0, 1, 2)), new Machine("b", List.of(3, 4, 5))), List.of("a", "b", "c"))
plan(List.of(new Machine("a", List.of(0, 1)), new Machine("b", List.of(2, 3))), List.of("a", "b"))
plan(List.of(new Machine("a", List.of(0, 1)), new Machine("b", List.of(2, 3)), new Machine("c", List.of(4, 5))), List.of("a", "b"))
plan(List.of(new Machine("a", List.of(0, 1, 2, 3, 4)), new Machine("b", List.of())), List.of("a", "b"))
plan(eight(), List.of("abcdefghijkl".split(""))).size()
