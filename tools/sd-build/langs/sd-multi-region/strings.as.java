//== starter
static List<String> brokenSteps(List<String> steps, Map<String, List<String>> needs, Set<String> dead) {
    // your code here
    return List.of("?");
}
//== solution
static List<String> brokenSteps(List<String> steps, Map<String, List<String>> needs, Set<String> dead) {
    return steps.stream().filter(step -> hit(step, needs, dead)).toList();
}

static boolean hit(String name, Map<String, List<String>> needs, Set<String> dead) {
    Set<String> seen = new HashSet<>();
    Deque<String> todo = new ArrayDeque<>(List.of(name));
    while (!todo.isEmpty()) {
        String x = todo.pop();
        if (dead.contains(x)) return true;
        if (seen.add(x)) todo.addAll(needs.getOrDefault(x, List.of()));     // add says true only the first time
    }
    return false;
}
//== tests
brokenSteps(List.of("login", "promote", "dns"), Map.of("login", List.of("idp"), "idp", List.of("db-a"), "dns", List.of("control")), Set.of("db-a"))
brokenSteps(List.of("login", "promote", "dns"), Map.of("login", List.of("idp"), "idp", List.of("db-a"), "dns", List.of("control")), Set.of("db-a", "control"))
brokenSteps(List.of("a"), Map.of("a", List.of("b"), "b", List.of("a")), Set.of("c"))
brokenSteps(List.of("a", "b"), Map.of(), Set.of("b"))
