//== starter
record Report(String id, String customer, int month, int calls, int late) {}

record Bill(String customer, int month, int calls) {
    public String toString() {
        return "[" + customer + ", " + month + ", " + calls + "]";
    }
}

static List<Bill> bills(List<Report> reports, int wait) {
    // your code here
    return List.of(new Bill("?", 0, 0));
}
//== solution
record Report(String id, String customer, int month, int calls, int late) {}

record Bill(String customer, int month, int calls) {
    public String toString() {
        return "[" + customer + ", " + month + ", " + calls + "]";
    }
}

static List<Bill> bills(List<Report> reports, int wait) {
    var seen = new HashSet<String>();
    var sums = new TreeMap<String, Map<Integer, Integer>>();         // customer -> month -> calls, both sorted
    for (var r : reports) {
        if (!seen.add(r.id())) continue;
        int month = r.late() <= wait ? r.month() : r.month() + 1;
        sums.computeIfAbsent(r.customer(), c -> new TreeMap<>()).merge(month, r.calls(), Integer::sum);
    }
    var bills = new ArrayList<Bill>();
    sums.forEach((customer, months) -> months.forEach((month, calls) -> bills.add(new Bill(customer, month, calls))));
    return bills;
}
//== tests
bills(List.of(new Report("a", "Kaya", 3, 500, 0), new Report("a", "Kaya", 3, 500, 1), new Report("b", "Kaya", 3, 200, 9)), 3)
bills(List.of(new Report("a", "Kaya", 3, 500, 2), new Report("b", "Ortiz", 3, 100, 0), new Report("c", "Kaya", 4, 50, 0)), 3)
bills(List.of(new Report("a", "Kaya", 3, 500, 5), new Report("b", "Kaya", 4, 70, 0)), 0)
bills(List.of(), 3)
