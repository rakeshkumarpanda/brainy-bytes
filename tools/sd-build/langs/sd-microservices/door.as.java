//== starter
static String route(String path, int user, Map<String, Integer> plan) {
    // plan.keySet() gives the beginnings.
    return "";
}
//== solution
static String route(String path, int user, Map<String, Integer> plan) {
    return plan.keySet().stream()
        .filter(path::startsWith)
        .max(Comparator.comparing(String::length))
        .map(p -> user % 100 < plan.get(p) ? "new" : "old")
        .orElse("old");
}
//== tests
route("/price/7", 105, Map.of("/price", 10))
route("/price/7", 110, Map.of("/price", 10))
route("/price/students", 5, Map.of("/price", 100, "/price/students", 0))
route("/basket", 5, Map.of("/price", 100))
route("/basket", 99, Map.of("/", 100))
