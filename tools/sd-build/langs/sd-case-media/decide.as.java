//== starter
static Map<String, String> decide(Map<String, String> laptop, Map<String, String> base, Map<String, String> server) {
    // your code here. get gives null for a path that is not there. A TreeMap keeps the paths in order
    return Map.of();
}

// show writes the actions as text, so that the tests can print them
static String show(Map<String, String> actions) {
    return actions.toString().replace("=", ": ");
}
//== solution
static Map<String, String> decide(Map<String, String> laptop, Map<String, String> base, Map<String, String> server) {
    Set<String> paths = new TreeSet<>(laptop.keySet());
    paths.addAll(base.keySet());
    paths.addAll(server.keySet());
    Map<String, String> actions = new TreeMap<>();
    for (String path : paths) {
        String here = laptop.get(path), old = base.get(path), there = server.get(path);
        if (Objects.equals(here, there)) continue;
        if (Objects.equals(there, old)) {                 // only the laptop has changed it
            actions.put(path, here != null ? "up" : "delete on server");
        } else if (Objects.equals(here, old)) {           // only the server has changed it
            actions.put(path, there != null ? "down" : "delete on laptop");
        } else if (here == null) {
            actions.put(path, "down");
        } else if (there == null) {
            actions.put(path, "up");
        } else {
            actions.put(path, "conflict");
        }
    }
    return actions;
}

// show writes the actions as text, so that the tests can print them
static String show(Map<String, String> actions) {
    return actions.toString().replace("=", ": ");
}
//== tests
show(decide(Map.of("a", "1"), Map.of("a", "1"), Map.of()))
show(decide(Map.of("a", "1"), Map.of(), Map.of()))
show(decide(Map.of("a", "2", "b", "x"), Map.of("a", "1", "b", "x"), Map.of("a", "3", "b", "y")))
show(decide(Map.of(), Map.of("a", "1", "c", "1"), Map.of("a", "2", "c", "1")))
