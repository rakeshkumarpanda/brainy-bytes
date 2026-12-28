//== starter
record Key(String channel, int bucket) {}
// The result: the messages, newest first, and the number of partitions that were asked. The tests print it with toString.
record Found(List<Integer> messages, int asked) {
    public String toString() {
        return "(" + messages + ", " + asked + ")";
    }
}

static Found newest(Map<Key, List<Integer>> partitions, String channel, int bucket, int n) {
    // your code here
    return new Found(List.of(), 0);
}
//== solution
record Key(String channel, int bucket) {}
// The result: the messages, newest first, and the number of partitions that were asked. The tests print it with toString.
record Found(List<Integer> messages, int asked) {
    public String toString() {
        return "(" + messages + ", " + asked + ")";
    }
}

static Found newest(Map<Key, List<Integer>> partitions, String channel, int bucket, int n) {
    List<Integer> messages = new ArrayList<>();
    int asked = 0;
    for (; bucket >= 0 && messages.size() < n; bucket--) {
        List<Integer> rows = partitions.getOrDefault(new Key(channel, bucket), List.of());
        asked++;
        for (int i = rows.size() - 1; i >= 0 && messages.size() < n; i--) messages.add(rows.get(i));
    }
    return new Found(messages, asked);
}
//== tests
newest(Map.of(new Key("a", 2), List.of(21, 22), new Key("a", 1), List.of(11, 12, 13)), "a", 2, 3)
newest(Map.of(new Key("a", 2), List.of(21, 22, 23)), "a", 2, 2)
newest(Map.of(new Key("a", 0), List.of(1)), "a", 3, 5)
newest(Map.of(new Key("b", 1), List.of(5)), "a", 1, 1)
