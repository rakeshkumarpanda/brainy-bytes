//== starter
// one visit: the second and the site
record Visit(int second, String site) {
    public String toString() { return "(" + second + ", " + site + ")"; }
}

static List<Visit> visits(List<String> pages, int gap) {
    // your code here
    return List.of(new Visit(-1, "?"));
}
//== solution
// one visit: the second and the site
record Visit(int second, String site) {
    public String toString() { return "(" + second + ", " + site + ")"; }
}

static List<Visit> visits(List<String> pages, int gap) {
    List<String> left = new ArrayList<>(pages);
    List<Visit> out = new ArrayList<>();
    Map<String, Integer> rested = new HashMap<>();
    int now = 0;
    while (!left.isEmpty()) {
        int best = 0, at = Integer.MAX_VALUE;
        for (int i = 0; i < left.size(); i++) {
            int start = Math.max(now, rested.getOrDefault(left.get(i), 0));      // the second at which it could begin
            if (start < at) {                                                    // among equals the older page stays
                best = i;
                at = start;
            }
        }
        String site = left.remove(best);
        out.add(new Visit(at, site));
        rested.put(site, at + gap);
        now = at + 1;
    }
    return out;
}
//== tests
visits(List.of("a", "a", "b"), 5)
visits(List.of("a", "a", "b", "b", "c"), 3)
visits(List.of("a", "a"), 1)
visits(List.of(), 5)
