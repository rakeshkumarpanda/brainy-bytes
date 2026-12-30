//== starter
record Lookup(int second, String name) {}

static int upstreamQueries(List<Lookup> lookups, int ttl) {
    // your code here
    return -1;
}
//== solution
record Lookup(int second, String name) {}

static int upstreamQueries(List<Lookup> lookups, int ttl) {
    Map<String, Integer> expires = new HashMap<>();
    int count = 0;
    for (Lookup look : lookups) {
        if (expires.containsKey(look.name()) && look.second() < expires.get(look.name())) continue;
        expires.put(look.name(), look.second() + ttl);
        count++;
    }
    return count;
}
//== tests
upstreamQueries(List.of(new Lookup(0, "a"), new Lookup(1, "a"), new Lookup(3, "b"), new Lookup(4, "a"), new Lookup(6, "a"), new Lookup(7, "b"), new Lookup(12, "a")), 5)
upstreamQueries(List.of(new Lookup(0, "a"), new Lookup(59, "a"), new Lookup(60, "a")), 60)
upstreamQueries(List.of(), 30)
upstreamQueries(List.of(new Lookup(0, "x"), new Lookup(0, "y"), new Lookup(0, "x")), 1)
