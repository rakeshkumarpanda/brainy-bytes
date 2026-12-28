//== starter
record Scan(String eventId, int scannedAt, String status) {}

record State(int scans, String status) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "(" + scans + ", " + status + ")";
    }
}

static State state(List<Scan> scans) {
    // your code here
    return new State(-1, "?");
}
//== solution
record Scan(String eventId, int scannedAt, String status) {}

record State(int scans, String status) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "(" + scans + ", " + status + ")";
    }
}

static State state(List<Scan> scans) {
    Set<String> events = new HashSet<>();
    Scan latest = null;
    for (Scan scan : scans) {
        events.add(scan.eventId());                      // a set keeps every id once
        if (latest == null || scan.scannedAt() > latest.scannedAt()) latest = scan;
    }
    return new State(events.size(), latest == null ? null : latest.status());
}
//== tests
state(List.of(new Scan("a", 1, "in"), new Scan("b", 5, "done"), new Scan("c", 3, "moving")))
state(List.of(new Scan("a", 1, "in"), new Scan("a", 1, "in")))
state(List.of())
state(List.of(new Scan("z", 9, "done"), new Scan("y", 2, "in"), new Scan("z", 9, "done")))
