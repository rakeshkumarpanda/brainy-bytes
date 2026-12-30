//== starter
record Event(int number, String text) {}

// The result is a list of texts, or the single text "load". Both are objects, so the return type is Object.
static Object resume(List<Event> memory, int newest, int last) {
    // your code here
    return "?";
}
//== solution
record Event(int number, String text) {}

// The result is a list of texts, or the single text "load". Both are objects, so the return type is Object.
static Object resume(List<Event> memory, int newest, int last) {
    if (last > newest) return "load";
    List<String> missed = memory.stream().filter(e -> e.number() > last).map(Event::text).toList();
    if (missed.size() != newest - last) return "load";          // there must be exactly this many
    return missed;
}
//== tests
resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 3)
resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 5)
resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 2)
resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 9)
resume(List.of(), 5, 5)
resume(List.of(), 5, 4)
resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 4)
