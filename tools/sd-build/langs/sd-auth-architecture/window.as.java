//== starter
// push and cache are null if the service has none
record Service(int exp, Integer push, Cache cache) {}
record Cache(int askedAt, int seconds) {}
record Window(int seconds, String name) {
    @Override public String toString() { return "(" + seconds + ", " + name + ")"; }
}

static List<Window> windows(Map<String, Service> services, int revokedAt) {
    // your code here
    return List.of(new Window(-1, "?"));
}
//== solution
// push and cache are null if the service has none
record Service(int exp, Integer push, Cache cache) {}
record Cache(int askedAt, int seconds) {}
record Window(int seconds, String name) {
    @Override public String toString() { return "(" + seconds + ", " + name + ")"; }
}

static List<Window> windows(Map<String, Service> services, int revokedAt) {
    List<Window> out = new ArrayList<>();
    for (String name : services.keySet()) {
        Service s = services.get(name);
        int end = s.exp();
        if (s.push() != null) end = Math.min(end, s.push());
        if (s.cache() != null) {
            Cache c = s.cache();
            end = Math.min(end, c.askedAt() >= revokedAt ? revokedAt : c.askedAt() + c.seconds());
        }
        out.add(new Window(Math.max(0, end - revokedAt), name));
    }
    out.sort((a, b) -> a.seconds() != b.seconds() ? b.seconds() - a.seconds() : a.name().compareTo(b.name()));
    return out;
}
//== tests
windows(Map.of("orders", new Service(600, null, null), "mail", new Service(600, 102, null)), 100)
windows(Map.of("a", new Service(600, null, new Cache(90, 30)), "b", new Service(110, null, new Cache(90, 30))), 100)
windows(Map.of("a", new Service(600, null, new Cache(100, 30)), "b", new Service(50, null, null)), 100)
windows(Map.of("a", new Service(600, null, new Cache(20, 30))), 100)
windows(Map.of(), 5)
