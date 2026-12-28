//== starter
record Fact(String who, String what) {}

static List<String> may(List<Fact> facts, String person, String thing) {
    // your code here
    return List.of();
}
//== solution
record Fact(String who, String what) {}

static List<String> may(List<Fact> facts, String person, String thing) {
    List<Fact> sorted = new ArrayList<>(facts);
    sorted.sort(Comparator.comparing(Fact::what));
    List<List<String>> chains = List.of(List.of(person));   // in alphabetical order on every level
    Set<String> seen = new HashSet<>(Set.of(person));
    while (!chains.isEmpty()) {
        List<List<String>> longer = new ArrayList<>();
        for (List<String> chain : chains) {
            for (Fact fact : sorted) {
                if (!fact.who().equals(chain.get(chain.size() - 1)) || !seen.add(fact.what())) continue;
                List<String> next = new ArrayList<>(chain);
                next.add(fact.what());
                if (fact.what().equals(thing)) return next;
                longer.add(next);
            }
        }
        chains = longer;
    }
    return null;
}
//== tests
may(List.of(new Fact("carl", "leads"), new Fact("leads", "team"), new Fact("team", "tea"), new Fact("tea", "plan")), "carl", "plan")
may(List.of(new Fact("carl", "leads"), new Fact("team", "tea"), new Fact("tea", "plan")), "carl", "plan")
may(List.of(new Fact("a", "g"), new Fact("g", "h"), new Fact("h", "g"), new Fact("h", "d")), "a", "d")
may(List.of(new Fact("a", "z"), new Fact("a", "b"), new Fact("z", "d"), new Fact("b", "d")), "a", "d")
may(List.of(new Fact("a", "b"), new Fact("b", "c"), new Fact("c", "d"), new Fact("a", "z"), new Fact("z", "d")), "a", "d")
may(List.of(new Fact("g", "h"), new Fact("h", "g")), "a", "g")
