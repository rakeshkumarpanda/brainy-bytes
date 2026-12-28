//== starter
record Result(List<Integer> boxes, int compared) {
    public String toString() { return "(" + boxes + ", " + compared + ")"; }
}

static Result compare(List<String> a, List<String> b) {
    // your code here
    return new Result(List.of(), 0);
}
//== solution
record Result(List<Integer> boxes, int compared) {
    public String toString() { return "(" + boxes + ", " + compared + ")"; }
}

static List<List<String>> tree(List<String> level) {
    List<List<String>> levels = new ArrayList<>();
    levels.add(level);
    while (level.size() > 1) {
        List<String> above = new ArrayList<>();
        for (int i = 0; i < level.size(); i += 2) above.add("(" + level.get(i) + level.get(i + 1) + ")");
        level = above;
        levels.add(0, level);
    }
    return levels;
}

static Result compare(List<String> a, List<String> b) {
    List<List<String>> left = tree(a), right = tree(b);
    List<Integer> look = List.of(0), bad = List.of();
    int compared = 0;
    for (int depth = 0; depth < left.size(); depth++) {
        compared += look.size();
        bad = new ArrayList<>();
        for (int i : look) {
            if (!left.get(depth).get(i).equals(right.get(depth).get(i))) bad.add(i);
        }
        look = new ArrayList<>();
        for (int i : bad) {
            look.add(2 * i);
            look.add(2 * i + 1);
        }
    }
    return new Result(bad, compared);
}
//== tests
compare(List.of("abcdefgh".split("")), List.of("abcdXfgh".split("")))
compare(List.of("abcdefgh".split("")), List.of("abcdefgh".split("")))
compare(List.of("abcd".split("")), List.of("Xbcd".split("")))
compare(List.of("abcd".split("")), List.of("XbcY".split("")))
compare(List.of("a"), List.of("b"))
