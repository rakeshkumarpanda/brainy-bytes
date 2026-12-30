//== starter
static List<Integer> serve(Map<String, List<Integer>> jobs, Map<String, Integer> weight, int n) {
    // your code here
    return List.of(-1);
}
//== solution
static List<Integer> serve(Map<String, List<Integer>> jobs, Map<String, Integer> weight, int n) {
    List<Integer> out = new ArrayList<>();
    Map<String, Integer> served = new HashMap<>();        // how many jobs of a tenant are done, so jobs stays as it is
    boolean more = true;
    while (more) {
        more = false;
        for (String tenant : new TreeSet<>(jobs.keySet())) {
            List<Integer> line = jobs.get(tenant);
            for (int i = 0; i < weight.getOrDefault(tenant, 1); i++) {
                int at = served.getOrDefault(tenant, 0);
                if (at >= line.size() || out.size() >= n) break;
                out.add(line.get(at));
                served.put(tenant, at + 1);
                more = true;
            }
        }
    }
    return out;
}
//== tests
serve(Map.of("w", List.of(1, 2, 3, 4, 5), "a", List.of(10), "b", List.of(20, 21)), Map.of(), 99)
serve(Map.of("w", List.of(1, 2, 3, 4, 5), "a", List.of(10, 11)), Map.of("w", 3), 99)
serve(Map.of("w", List.of(1, 2, 3, 4, 5), "a", List.of(10, 11)), Map.of("w", 3), 4)
serve(Map.of("a", List.of(), "b", List.of(7)), Map.of(), 5)
serve(Map.of(), Map.of(), 5)
serve(Map.of("a", List.of(1, 2)), Map.of(), 0)
