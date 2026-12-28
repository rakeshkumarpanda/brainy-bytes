//== starter
// kind is "ask" or "done"
record Event(String kind, String id, int tokens) {}

static List<Object> budget(int limit, List<Event> events) {
    // your code here. Return List.of(passed, used, lent)
    return List.of(List.of(), 0, -1);
}
//== solution
// kind is "ask" or "done"
record Event(String kind, String id, int tokens) {}

static List<Object> budget(int limit, List<Event> events) {
    int used = 0, lent = 0;
    Map<String, Integer> loans = new HashMap<>();
    List<String> passed = new ArrayList<>();
    for (Event e : events) {
        if (e.kind().equals("ask")) {
            if (used + lent + e.tokens() <= limit) {
                loans.put(e.id(), e.tokens());
                lent += e.tokens();
                passed.add(e.id());
            }
        } else if (loans.containsKey(e.id())) {
            lent -= loans.remove(e.id());
            used += e.tokens();
        }
    }
    return List.of(passed, used, lent);
}
//== tests
budget(100, List.of(new Event("ask", "a", 60), new Event("ask", "b", 60), new Event("done", "a", 30), new Event("ask", "c", 60)))
budget(100, List.of(new Event("ask", "a", 100), new Event("done", "a", 10), new Event("done", "a", 10)))
budget(50, List.of(new Event("ask", "a", 51), new Event("done", "a", 40)))
budget(10, List.of())
