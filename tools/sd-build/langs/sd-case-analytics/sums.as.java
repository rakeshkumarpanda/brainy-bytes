//== starter
record Click(String id, int happened, int arrived) {}

// two maps from minute to clicks
record Result(Map<Integer, Integer> live, Map<Integer, Integer> late) {
    public String toString() { return ("(" + live + ", " + late + ")").replace("=", ": "); }
}

static Result sums(List<Click> clicks, int wait) {
    // your code here
    return new Result(Map.of(99, 0), Map.of());
}
//== solution
record Click(String id, int happened, int arrived) {}

// two maps from minute to clicks
record Result(Map<Integer, Integer> live, Map<Integer, Integer> late) {
    public String toString() { return ("(" + live + ", " + late + ")").replace("=", ": "); }
}

static Result sums(List<Click> clicks, int wait) {
    Map<Integer, Integer> live = new TreeMap<>(), late = new TreeMap<>();
    Set<String> seen = new HashSet<>();
    for (Click click : clicks) {
        if (!seen.add(click.id())) continue;             // add says false if the id was there already
        int minute = click.happened() / 60;
        var box = click.arrived() <= (minute + 1) * 60 + wait ? live : late;
        box.merge(minute, 1, Integer::sum);
    }
    return new Result(live, late);
}
//== tests
sums(List.of(new Click("a", 5, 7), new Click("b", 50, 66), new Click("b", 50, 68), new Click("c", 62, 63), new Click("d", 58, 95)), 10)
sums(List.of(new Click("a", 59, 70), new Click("b", 59, 71)), 10)
sums(List.of(new Click("a", 1, 200), new Click("a", 1, 201)), 0)
sums(List.of(), 10)
