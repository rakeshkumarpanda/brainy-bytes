//== starter
static List<String> buildOrder(Map<String, List<String>> needs) {
    // your code here
    return List.of("?");
}
//== solution
static List<String> buildOrder(Map<String, List<String>> needs) {
    TreeSet<String> left = new TreeSet<>(needs.keySet());         // in alphabetical order
    for (List<String> parts : needs.values()) left.addAll(parts);
    List<String> done = new ArrayList<>();
    while (!left.isEmpty()) {
        String next = null;
        for (String part : left) {
            if (done.containsAll(needs.getOrDefault(part, List.of()))) {
                next = part;
                break;
            }
        }
        if (next == null) return null;
        done.add(next);
        left.remove(next);
    }
    return done;
}
//== tests
buildOrder(Map.of("service", List.of("repo", "clock"), "repo", List.of("pool"), "pool", List.of("config")))
buildOrder(Map.of("orders", List.of("invoices"), "invoices", List.of("orders")))
buildOrder(Map.of("web", List.of("orders"), "admin", List.of("orders"), "orders", List.of()))
buildOrder(Map.of())
