//== starter
record Range(int start, int length) {
    @Override public String toString() { return "(" + start + ", " + length + ")"; }
}

static List<Range> rewrite(int start, int length, int q, int n) {
    // your code here
    return List.of();
}
//== solution
record Range(int start, int length) {
    @Override public String toString() { return "(" + start + ", " + length + ")"; }
}

static List<Range> rewrite(int start, int length, int q, int n) {
    if (q <= start) return List.of(new Range(start + n, length));
    if (q >= start + length) return List.of(new Range(start, length));
    int left = q - start;
    return List.of(new Range(start, left), new Range(start + n, length - left));
}
//== tests
rewrite(5, 3, 2, 4)
rewrite(5, 3, 8, 4)
rewrite(5, 3, 5, 1)
rewrite(5, 3, 6, 2)
rewrite(0, 10, 9, 1)
