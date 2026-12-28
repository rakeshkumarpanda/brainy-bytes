//== starter
record Event(int second, String what, String worker) {}

// who finished, null if nobody did, and the number of loans
record Result(String done, int loans) {
    public String toString() { return "(" + done + ", " + loans + ")"; }
}

static Result ledger(List<Event> events, int lease) {
    // your code here
    return new Result("?", 0);
}
//== solution
record Event(int second, String what, String worker) {}

// who finished, null if nobody did, and the number of loans
record Result(String done, int loans) {
    public String toString() { return "(" + done + ", " + loans + ")"; }
}

static Result ledger(List<Event> events, int lease) {
    String holder = null;
    int until = 0, number = 0;
    for (Event event : events) {
        if (event.what().equals("take") && (holder == null || event.second() >= until)) {
            holder = event.worker();
            until = event.second() + lease;
            number++;
        } else if (event.what().equals("finish") && event.worker().equals(holder)) {
            return new Result(holder, number);           // nothing changes after this
        }
    }
    return new Result(null, number);
}
//== tests
ledger(List.of(new Event(0, "take", "A"), new Event(70, "take", "B"), new Event(90, "finish", "B"), new Event(95, "finish", "A")), 60)
ledger(List.of(new Event(0, "take", "A"), new Event(30, "take", "B"), new Event(50, "finish", "A")), 60)
ledger(List.of(new Event(0, "take", "A"), new Event(60, "take", "B"), new Event(61, "finish", "A")), 60)
ledger(List.of(new Event(0, "take", "A"), new Event(80, "finish", "A")), 60)
