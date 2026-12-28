//== starter
record Version(Map<String, Integer> clock, String value) {}

static String relation(Map<String, Integer> a, Map<String, Integer> b) {
    // your code here
    return "equal";
}

static List<String> keep(List<Version> versions) {
    // your code here
    return versions.stream().map(Version::value).toList();
}
//== solution
record Version(Map<String, Integer> clock, String value) {}

static String relation(Map<String, Integer> a, Map<String, Integer> b) {
    Set<String> names = new HashSet<>(a.keySet());
    names.addAll(b.keySet());
    boolean less = names.stream().allMatch(n -> a.getOrDefault(n, 0) <= b.getOrDefault(n, 0));
    boolean more = names.stream().allMatch(n -> a.getOrDefault(n, 0) >= b.getOrDefault(n, 0));
    if (less && more) return "equal";
    return less ? "before" : more ? "after" : "concurrent";
}

static List<String> keep(List<Version> versions) {
    List<String> good = new ArrayList<>();
    for (int i = 0; i < versions.size(); i++) {
        var clock = versions.get(i).clock();
        boolean older = versions.stream().anyMatch(v -> relation(clock, v.clock()).equals("before"));
        boolean twin = versions.subList(0, i).stream().anyMatch(v -> relation(clock, v.clock()).equals("equal"));
        if (!older && !twin) good.add(versions.get(i).value());
    }
    return good;
}
//== tests
relation(Map.of("p", 1), Map.of("p", 2))
relation(Map.of("p", 2), Map.of("p", 1, "l", 1))
relation(Map.of("p", 1, "l", 0), Map.of("p", 1))
keep(List.of(new Version(Map.of("p", 1), "milk"), new Version(Map.of("p", 2), "tea"), new Version(Map.of("p", 1, "l", 1), "rice")))
keep(List.of(new Version(Map.of("p", 2, "l", 1), "all"), new Version(Map.of("p", 2), "tea"), new Version(Map.of("p", 1, "l", 1), "rice")))
keep(List.of(new Version(Map.of("p", 1), "a"), new Version(Map.of("p", 1), "b")))
