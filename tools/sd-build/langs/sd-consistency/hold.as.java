//== starter
record Message(String writer, int number, Map<String, Integer> seen) {}

static List<List<Object>> deliver(List<Message> messages) {
    List<List<Object>> out = new ArrayList<>();
    // your code here. Add each shown message as List.of(writer, number)
    for (Message m : messages) out.add(List.of(m.writer(), m.number()));
    return out;
}
//== solution
record Message(String writer, int number, Map<String, Integer> seen) {}

static boolean free(Message m, Map<String, Integer> shown) {
    if (m.number() != shown.getOrDefault(m.writer(), 0) + 1) return false;
    for (String other : m.seen().keySet()) {
        if (shown.getOrDefault(other, 0) < m.seen().get(other)) return false;
    }
    return true;
}

static List<List<Object>> deliver(List<Message> messages) {
    Map<String, Integer> shown = new HashMap<>();             // writer -> the last number that was shown
    List<List<Object>> out = new ArrayList<>();
    List<Message> waiting = new ArrayList<>();
    for (Message arrived : messages) {
        waiting.add(arrived);
        int at = 0;
        while (at < waiting.size()) {
            Message m = waiting.get(at);
            if (free(m, shown)) {
                waiting.remove(at);
                shown.put(m.writer(), m.number());
                out.add(List.of(m.writer(), m.number()));
                at = 0;                                       // one message can set free several others, so look again
            } else {
                at++;
            }
        }
    }
    return out;
}
//== tests
deliver(List.of(new Message("asha", 1, Map.of()), new Message("bilal", 1, Map.of("asha", 2)), new Message("asha", 2, Map.of())))
deliver(List.of(new Message("asha", 2, Map.of()), new Message("chen", 1, Map.of()), new Message("asha", 1, Map.of())))
deliver(List.of(new Message("asha", 1, Map.of()), new Message("asha", 1, Map.of()), new Message("asha", 2, Map.of())))
deliver(List.of(new Message("c", 1, Map.of("b", 1)), new Message("b", 1, Map.of("a", 1)), new Message("a", 1, Map.of())))
deliver(List.of(new Message("a", 2, Map.of()), new Message("b", 1, Map.of("a", 2))))
