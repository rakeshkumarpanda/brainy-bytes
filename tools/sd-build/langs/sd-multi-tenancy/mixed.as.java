//== starter
record Entry(String tenant, String action, String key) {}

static List<String> mixed(List<Entry> log) {
    // your code here
    return List.of("?");
}
//== solution
record Entry(String tenant, String action, String key) {}

static List<String> mixed(List<Entry> log) {
    Map<String, String> last = new HashMap<>();
    TreeSet<String> bad = new TreeSet<>();                // sorted, and each key once
    for (Entry e : log) {
        if (e.action().equals("set")) last.put(e.key(), e.tenant());
        else if (last.containsKey(e.key()) && !last.get(e.key()).equals(e.tenant())) bad.add(e.key());
    }
    return new ArrayList<>(bad);
}
//== tests
mixed(List.of(new Entry("north", "set", "total"), new Entry("south", "get", "total")))
mixed(List.of(new Entry("north", "set", "n:total"), new Entry("south", "set", "s:total"), new Entry("north", "get", "n:total"), new Entry("south", "get", "s:total")))
mixed(List.of(new Entry("north", "set", "a"), new Entry("south", "set", "a"), new Entry("south", "get", "a")))
mixed(List.of(new Entry("north", "set", "b"), new Entry("south", "set", "b"), new Entry("north", "get", "b"), new Entry("south", "get", "c"), new Entry("x", "set", "a"), new Entry("y", "get", "a"), new Entry("y", "get", "a")))
mixed(List.of())
