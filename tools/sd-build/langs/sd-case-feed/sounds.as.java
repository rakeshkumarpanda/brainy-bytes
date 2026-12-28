//== starter
record Event(int second, String id, String kind) {}

static List<String> sounds(List<Event> events, Set<String> off, int limit) {
    // your code here
    return List.of();
}
//== solution
record Event(int second, String id, String kind) {}

static List<String> sounds(List<Event> events, Set<String> off, int limit) {
    Set<String> seen = new HashSet<>();
    Deque<Integer> counted = new ArrayDeque<>();        // the seconds of the sounds that count, the oldest one first
    List<String> out = new ArrayList<>();
    for (Event e : events) {
        if (off.contains(e.kind()) || !seen.add(e.id())) continue;      // add says false for an id that was there
        if (e.kind().equals("order")) {
            out.add(e.id());
            continue;
        }
        while (!counted.isEmpty() && counted.peekFirst() <= e.second() - 3600) counted.pollFirst();
        if (counted.size() < limit) {
            counted.addLast(e.second());
            out.add(e.id());
        }
    }
    return out;
}
//== tests
sounds(List.of(new Event(0, "a", "comment"), new Event(5, "a", "comment"), new Event(9, "b", "ad")), Set.of("ad"), 2)
sounds(List.of(new Event(0, "a", "reply"), new Event(10, "b", "reply"), new Event(20, "c", "order"), new Event(30, "d", "reply")), Set.of(), 2)
sounds(List.of(new Event(0, "a", "reply"), new Event(3600, "b", "reply")), Set.of(), 1)
sounds(List.of(new Event(0, "a", "reply"), new Event(3599, "b", "reply"), new Event(3601, "c", "reply")), Set.of(), 1)
