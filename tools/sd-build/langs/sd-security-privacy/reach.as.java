//== starter
static List<String> reach(Map<String, List<String>> rights, String start) {
    // your code here
    return List.of("?");
}
//== solution
static List<String> reach(Map<String, List<String>> rights, String start) {
    var seen = new TreeSet<>(Set.of(start));
    var todo = new ArrayDeque<>(List.of(start));
    while (!todo.isEmpty()) {
        for (String part : rights.getOrDefault(todo.pop(), List.of())) {
            if (seen.add(part)) todo.push(part);
        }
    }
    seen.remove(start);
    return List.copyOf(seen);
}
//== tests
reach(Map.of("web", List.of("orders"), "orders", List.of("db", "queue"), "queue", List.of(), "db", List.of(), "salaries", List.of("db")), "web")
reach(Map.of("web", List.of(), "orders", List.of("db"), "db", List.of()), "web")
reach(Map.of("a", List.of("b"), "b", List.of("c"), "c", List.of("a")), "a")
reach(Map.of("build", List.of("registry", "secrets"), "secrets", List.of("db", "payments")), "build")
