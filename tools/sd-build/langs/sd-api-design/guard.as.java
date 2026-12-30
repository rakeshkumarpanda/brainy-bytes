//== starter
record Contract(Map<String, Boolean> request, Map<String, String> answer) {}

static List<String> breaks(Contract before, Contract after) {
    // your code here
    return List.of("?");
}
//== solution
record Contract(Map<String, Boolean> request, Map<String, String> answer) {}

static List<String> breaks(Contract before, Contract after) {
    Set<String> bad = new TreeSet<>();                  // keeps the names sorted and each name once
    after.request().forEach((field, needed) -> {
        if (needed && !before.request().getOrDefault(field, false)) bad.add(field);
    });
    before.answer().forEach((field, type) -> {
        if (!type.equals(after.answer().get(field))) bad.add(field);
    });
    return new ArrayList<>(bad);
}
//== tests
breaks(new Contract(Map.of("a", true), Map.of("x", "int")), new Contract(Map.of("a", true), Map.of("x", "int", "y", "int")))
breaks(new Contract(Map.of("a", true), Map.of("x", "int")), new Contract(Map.of("a", true, "b", true, "c", false), Map.of("x", "text")))
breaks(new Contract(Map.of("a", false), Map.of("x", "int", "z", "int")), new Contract(Map.of("a", true), Map.of("x", "int")))
breaks(new Contract(Map.of("a", true), Map.of()), new Contract(Map.of(), Map.of()))
breaks(new Contract(Map.of(), Map.of("n", "int")), new Contract(Map.of("n", true), Map.of()))
