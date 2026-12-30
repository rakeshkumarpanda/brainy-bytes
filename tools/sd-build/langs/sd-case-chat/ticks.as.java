//== starter
record Mark(int delivered, int read) {
    @Override public String toString() { return "(" + delivered + ", " + read + ")"; }
}

static String ticks(int n, List<Mark> marks) {
    // your code here
    return "";
}

static Mark merge(Mark old, Mark fresh) {
    // your code here
    return old;
}
//== solution
record Mark(int delivered, int read) {
    @Override public String toString() { return "(" + delivered + ", " + read + ")"; }
}

static String ticks(int n, List<Mark> marks) {
    if (marks.stream().allMatch(m -> m.read() >= n)) return "read";
    if (marks.stream().allMatch(m -> m.delivered() >= n)) return "delivered";
    return "sent";
}

static Mark merge(Mark old, Mark fresh) {
    return new Mark(Math.max(old.delivered(), fresh.delivered()), Math.max(old.read(), fresh.read()));
}
//== tests
ticks(5, List.of(new Mark(7, 6), new Mark(5, 5)))
ticks(5, List.of(new Mark(7, 6), new Mark(5, 4)))
ticks(5, List.of(new Mark(7, 6), new Mark(4, 4)))
merge(new Mark(5, 3), new Mark(4, 4))
merge(merge(new Mark(0, 0), new Mark(9, 9)), new Mark(2, 1))
