//== starter
/** The three lists of the result. */
record Blast(List<String> down, List<String> part, List<String> fine) {
    public String toString() { return "{down: " + down + ", part: " + part + ", fine: " + fine + "}"; }
}

static Blast blast(Map<String, List<Integer>> hands, String bad) {
    // your code here
    return null;
}
//== solution
/** The three lists of the result. */
record Blast(List<String> down, List<String> part, List<String> fine) {
    public String toString() { return "{down: " + down + ", part: " + part + ", fine: " + fine + "}"; }
}

static Blast blast(Map<String, List<Integer>> hands, String bad) {
    Set<Integer> dead = new HashSet<>(hands.get(bad));
    Blast out = new Blast(new ArrayList<>(), new ArrayList<>(), new ArrayList<>());
    for (String name : new TreeSet<>(hands.keySet())) {
        if (name.equals(bad)) continue;
        List<Integer> hand = hands.get(name);
        if (dead.containsAll(hand)) out.down().add(name);
        else if (Collections.disjoint(dead, hand)) out.fine().add(name);
        else out.part().add(name);
    }
    return out;
}
//== tests
blast(Map.of("a", List.of(1, 4), "b", List.of(1, 2), "c", List.of(4, 1), "d", List.of(5, 6)), "a")
blast(Map.of("a", List.of(1, 2), "b", List.of(1, 2), "c", List.of(3, 4), "d", List.of(3, 4)), "c")
blast(Map.of("a", List.of(1)), "a")
