//== starter
// answer is "ok", "refused" or "unknown".
record Operation(int key, String answer) {}

static Operation op(int key, String answer) {
    return new Operation(key, answer);
}

static Map<String, List<Integer>> examine(List<Operation> history, List<Integer> end) {
    // your code here. The word final has a meaning in Java, so the list is called end.
    return new LinkedHashMap<>();
}

// writes the verdict as text for the tests
static String show(Map<String, List<Integer>> verdict) {
    return verdict.toString().replace("=", ": ");
}
//== solution
// answer is "ok", "refused" or "unknown".
record Operation(int key, String answer) {}

static Operation op(int key, String answer) {
    return new Operation(key, answer);
}

static Map<String, List<Integer>> examine(List<Operation> history, List<Integer> end) {
    var answers = new TreeMap<Integer, String>();
    for (var operation : history) answers.put(operation.key(), operation.answer());
    var there = new TreeSet<Integer>(end);
    var verdict = new LinkedHashMap<String, List<Integer>>();
    verdict.put("lost", answers.keySet().stream()
        .filter(k -> answers.get(k).equals("ok") && !there.contains(k)).toList());
    verdict.put("invented", there.stream()
        .filter(k -> !List.of("ok", "unknown").contains(answers.getOrDefault(k, "never sent"))).toList());
    verdict.put("double", there.stream()
        .filter(k -> Collections.frequency(end, k) > 1).toList());
    return verdict;
}

// writes the verdict as text for the tests
static String show(Map<String, List<Integer>> verdict) {
    return verdict.toString().replace("=", ": ");
}
//== tests
show(examine(List.of(op(1, "ok"), op(2, "unknown"), op(3, "ok")), List.of(1, 3)))
show(examine(List.of(op(1, "ok"), op(2, "unknown"), op(3, "ok")), List.of(1, 2)))
show(examine(List.of(op(1, "refused"), op(2, "ok")), List.of(1, 2, 2, 9)))
show(examine(List.of(), List.of()))
