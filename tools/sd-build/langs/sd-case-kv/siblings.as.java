//== starter
record Version(Set<String> seen, String value) {}

static List<String> survivors(List<Version> versions) {
    // your code here. a.containsAll(b) asks whether every name of b is in a
    return List.of("?");
}
//== solution
record Version(Set<String> seen, String value) {}

static List<String> survivors(List<Version> versions) {
    Set<Version> kept = new HashSet<>();                 // two equal records count once in a set
    for (Version v : versions) {
        boolean isOld = false;
        for (Version other : versions) {
            if (other.seen().containsAll(v.seen()) && other.seen().size() > v.seen().size()) isOld = true;
        }
        if (!isOld) kept.add(v);
    }
    return kept.stream().map(Version::value).sorted().toList();
}
//== tests
survivors(List.of(new Version(Set.of("C1"), "tea"), new Version(Set.of("C1", "C2"), "tea milk"), new Version(Set.of("C1", "C3"), "tea salt")))
survivors(List.of(new Version(Set.of("C1", "C2"), "tea milk"), new Version(Set.of("C1", "C2", "C3", "C4"), "all"), new Version(Set.of("C3", "C1"), "tea salt")))
survivors(List.of(new Version(Set.of("A1"), "x"), new Version(Set.of("A1"), "x")))
survivors(List.of(new Version(Set.of("A1"), "x"), new Version(Set.of("B1"), "a")))
survivors(List.of())
