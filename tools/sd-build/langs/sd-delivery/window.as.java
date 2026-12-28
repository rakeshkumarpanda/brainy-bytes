//== starter
record Event(int minute, String id, int rupees) {}

static int total(List<Event> events, int window) {
    // your code here
    return 0;
}
//== solution
record Event(int minute, String id, int rupees) {}

static int total(List<Event> events, int window) {
    Map<String, Integer> counted = new HashMap<>();       // id -> minute in which it was counted
    int result = 0;
    for (Event e : events) {
        if (counted.containsKey(e.id()) && e.minute() - counted.get(e.id()) < window) continue;
        counted.put(e.id(), e.minute());
        result += e.rupees();
    }
    return result;
}
//== tests
total(List.of(new Event(0, "a", 10), new Event(1, "a", 10)), 5)
total(List.of(new Event(0, "a", 10), new Event(5, "a", 10)), 5)
total(List.of(new Event(0, "a", 10), new Event(4, "a", 10), new Event(6, "a", 10)), 5)
total(List.of(new Event(0, "a", 10), new Event(1, "b", 20), new Event(3, "a", 10), new Event(9, "b", 20), new Event(12, "a", 10), new Event(12, "c", 5)), 10)
total(List.of(new Event(0, "a", 10), new Event(1, "b", 20), new Event(3, "a", 10), new Event(9, "b", 20), new Event(12, "a", 10), new Event(12, "c", 5)), 20)
total(List.of(), 5)
