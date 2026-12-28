//== starter
// The tests want the files of the laptop first and then the others. A LinkedHashMap keeps the order in which you put things in.
static Map<String, String> plan(Map<String, Integer> agreed, Map<String, Integer> laptop, Map<String, Integer> server) {
    // your code here
    return Map.of("nothing", "?");
}

// writes the plan as text for the tests
static String show(Map<String, String> plan) {
    return plan.toString().replace("=", ": ");
}
//== solution
// The tests want the files of the laptop first and then the others. A LinkedHashMap keeps the order in which you put things in.
static Map<String, String> plan(Map<String, Integer> agreed, Map<String, Integer> laptop, Map<String, Integer> server) {
    Set<String> names = new LinkedHashSet<>(laptop.keySet());
    names.addAll(server.keySet());
    names.addAll(agreed.keySet());
    Map<String, String> out = new LinkedHashMap<>();
    for (String name : names) {
        Integer a = agreed.get(name), l = laptop.get(name), s = server.get(name);       // null if there is no such file
        if (Objects.equals(l, s)) continue;
        if (Objects.equals(l, a)) out.put(name, s == null ? "delete here" : "download");
        else if (Objects.equals(s, a)) out.put(name, l == null ? "delete there" : "upload");
        else if (l == null) out.put(name, "download");
        else if (s == null) out.put(name, "upload");
        else out.put(name, "keep both");
    }
    return out;
}

// writes the plan as text for the tests
static String show(Map<String, String> plan) {
    return plan.toString().replace("=", ": ");
}
//== tests
show(plan(Map.of("a", 1), Map.of("a", 1), Map.of("a", 2)))
show(plan(Map.of("a", 1, "b", 1), Map.of("a", 1), Map.of("b", 1)))
show(plan(Map.of(), Map.of("n", 1), Map.of("m", 1)))
show(plan(Map.of("p", 1), Map.of("p", 2), Map.of("p", 3)))
show(plan(Map.of("p", 1, "q", 1), Map.of("p", 2), Map.of("q", 2)))
show(plan(Map.of("s", 1), Map.of("s", 5), Map.of("s", 5)))
