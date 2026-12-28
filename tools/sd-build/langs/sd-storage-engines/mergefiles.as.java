//== starter
// value is null for a tombstone
record Entry(int key, String value) {
    public String toString() {
        return "(" + key + ", " + value + ")";
    }
}

static List<Entry> mergeFiles(List<List<Entry>> files, boolean last) {
    // your code here
    return List.of(new Entry(0, "?"));
}
//== solution
// value is null for a tombstone
record Entry(int key, String value) {
    public String toString() {
        return "(" + key + ", " + value + ")";
    }
}

static List<Entry> mergeFiles(List<List<Entry>> files, boolean last) {
    TreeMap<Integer, Entry> newest = new TreeMap<>();       // sorted by the key
    for (int i = files.size() - 1; i >= 0; i--) {
        for (Entry entry : files.get(i)) newest.put(entry.key(), entry);
    }
    List<Entry> result = new ArrayList<>();
    for (Entry entry : newest.values()) {
        if (!last || entry.value() != null) result.add(entry);
    }
    return result;
}
//== tests
mergeFiles(List.of(List.of(new Entry(1, "new"), new Entry(3, "c")), List.of(new Entry(1, "old"), new Entry(2, "b"))), true)
mergeFiles(List.of(List.of(new Entry(2, null)), List.of(new Entry(1, "a"), new Entry(2, "b"))), true)
mergeFiles(List.of(List.of(new Entry(2, null)), List.of(new Entry(1, "a"), new Entry(2, "b"))), false)
mergeFiles(List.of(List.of(new Entry(5, "z")), List.of(new Entry(5, null)), List.of(new Entry(5, "y"))), true)
mergeFiles(List.of(), true)
