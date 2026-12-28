//== starter
record Row(String state, int time) {}

static List<List<String>> audit(Map<String, Row> rows, Map<String, Integer> objects, int now) {
    // your code here. Return List.of(keysToRemove, keysToReport)
    return List.of();
}
//== solution
record Row(String state, int time) {}

static List<List<String>> audit(Map<String, Row> rows, Map<String, Integer> objects, int now) {
    List<String> remove = new ArrayList<>();
    for (String key : objects.keySet()) {
        Row row = rows.get(key);
        if (row != null) {
            if (row.state().equals("deleted")) remove.add(key);
        } else if (now - objects.get(key) > 24) {
            remove.add(key);
        }
    }
    List<String> report = new ArrayList<>();
    for (String key : rows.keySet()) {
        if (rows.get(key).state().equals("ready") && !objects.containsKey(key)) report.add(key);
    }
    Collections.sort(remove);
    Collections.sort(report);
    return List.of(remove, report);
}
//== tests
audit(Map.of("a", new Row("ready", 0), "b", new Row("ready", 0)), Map.of("a", 1), 50)
audit(Map.of(), Map.of("x", 10, "y", 40), 50)
audit(Map.of("d", new Row("deleted", 45)), Map.of("d", 1), 50)
audit(Map.of("w", new Row("waiting", 49)), Map.of(), 50)
