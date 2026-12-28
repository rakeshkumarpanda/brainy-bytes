//== starter
record Op(String kind, int version, int start, int end) {}

static List<Integer> violations(List<Op> history) {
    // your code here
    return List.of();
}
//== solution
record Op(String kind, int version, int start, int end) {}

static List<Integer> violations(List<Op> history) {
    List<Integer> bad = new ArrayList<>();
    for (Op read : history) {
        if (!read.kind().equals("read")) continue;
        boolean tooOld = history.stream().anyMatch(op -> op.end() < read.start() && op.version() > read.version());
        boolean fromFuture = history.stream().anyMatch(op ->
                op.kind().equals("write") && op.version() == read.version() && op.start() > read.end());
        if (tooOld || fromFuture) bad.add(read.start());
    }
    Collections.sort(bad);
    return bad;
}
//== tests
violations(List.of(new Op("write", 1, 0, 6), new Op("read", 1, 2, 4), new Op("read", 0, 5, 8)))
violations(List.of(new Op("write", 1, 0, 6), new Op("read", 1, 2, 4), new Op("read", 0, 3, 8)))
violations(List.of(new Op("write", 1, 0, 2), new Op("read", 0, 3, 4), new Op("write", 2, 5, 9), new Op("read", 1, 6, 7)))
violations(List.of(new Op("read", 1, 0, 1), new Op("write", 1, 2, 3)))
violations(List.of(new Op("write", 1, 0, 2), new Op("write", 2, 3, 9), new Op("read", 2, 4, 5), new Op("read", 1, 6, 7), new Op("read", 1, 8, 10)))
