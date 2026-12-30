//== starter
static List<String> circle(Map<String, List<String>> uses) {
    // uses.getOrDefault(name, List.of()) helps with a module that is not in uses.
    return List.of("your code here");
}
//== solution
static List<String> circle(Map<String, List<String>> uses) {
    return uses.keySet().stream().filter(m -> reach(uses, m).contains(m)).sorted().toList();
}

static Set<String> reach(Map<String, List<String>> uses, String start) {
    var seen = new HashSet<String>();
    var todo = new ArrayDeque<String>(uses.getOrDefault(start, List.of()));
    while (!todo.isEmpty()) {
        String m = todo.pop();
        if (seen.add(m)) todo.addAll(uses.getOrDefault(m, List.of()));
    }
    return seen;
}
//== tests
circle(Map.of("orders", List.of("catalogue"), "payment", List.of("orders"), "catalogue", List.of()))
circle(Map.of("orders", List.of("payment"), "payment", List.of("orders"), "reports", List.of("orders")))
circle(Map.of("a", List.of("b"), "b", List.of("c"), "c", List.of("a"), "d", List.of("d")))
circle(Map.of("a", List.of("x")))
