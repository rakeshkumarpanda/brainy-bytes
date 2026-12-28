//== starter
record Event(String source, int minute, int amount) {}

/** The answer is a list of two things: the closed windows, each one as List.of(start, sum), and the dropped sum. */
static List<Object> stream(List<Event> events, int size, int slack) {
    List<List<Integer>> closed = new ArrayList<>();
    int dropped = 0;
    // your code here
    return List.of(closed, dropped);
}
//== solution
record Event(String source, int minute, int amount) {}

/** The answer is a list of two things: the closed windows, each one as List.of(start, sum), and the dropped sum. */
static List<Object> stream(List<Event> events, int size, int slack) {
    final int NEVER = -1_000_000;                              // far below every minute
    List<List<Integer>> closed = new ArrayList<>();
    Map<String, Integer> newest = new HashMap<>();
    for (Event e : events) newest.put(e.source(), NEVER);      // nothing seen yet from any source
    TreeMap<Integer, Integer> sums = new TreeMap<>();
    int dropped = 0, mark = NEVER;
    for (Event e : events) {
        int start = e.minute() - e.minute() % size;
        if (start + size <= mark) dropped += e.amount();
        else sums.merge(start, e.amount(), Integer::sum);
        newest.merge(e.source(), e.minute(), Integer::max);
        mark = Math.max(mark, Collections.min(newest.values()) - slack);
        while (!sums.isEmpty() && sums.firstKey() + size <= mark) {
            int first = sums.firstKey();
            closed.add(List.of(first, sums.remove(first)));
        }
    }
    return List.of(closed, dropped);
}
//== tests
stream(List.of(new Event("A", 1, 5), new Event("A", 6, 1)), 5, 0)
stream(List.of(new Event("A", 1, 5), new Event("A", 6, 1), new Event("A", 2, 7)), 5, 0)
stream(List.of(new Event("A", 1, 5), new Event("A", 6, 1), new Event("A", 2, 7), new Event("A", 8, 1)), 5, 3)
stream(List.of(new Event("A", 1, 1), new Event("A", 20, 1), new Event("B", 3, 1)), 5, 0)
stream(List.of(new Event("A", 1, 1), new Event("B", 2, 2), new Event("A", 12, 3), new Event("B", 11, 4), new Event("B", 7, 9)), 5, 0)
stream(List.of(), 5, 0)
