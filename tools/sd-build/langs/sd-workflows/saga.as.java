//== starter
/** tries is null when the step has no undo. */
record Step(String name, boolean ok, Integer tries) {}

static List<String> saga(List<Step> steps) {
    // your code here
    return List.of();
}
//== solution
/** tries is null when the step has no undo. */
record Step(String name, boolean ok, Integer tries) {}

static List<String> saga(List<Step> steps) {
    List<String> calls = new ArrayList<>();
    List<Step> done = new ArrayList<>();
    for (Step step : steps) {
        calls.add("do " + step.name());
        if (!step.ok()) {
            for (Step old : done.reversed()) {
                if (old.tries() == null) calls.add("person " + old.name());
                else calls.addAll(Collections.nCopies(old.tries(), "undo " + old.name()));
            }
            return calls;
        }
        done.add(step);
    }
    return calls;
}
//== tests
saga(List.of(new Step("flight", true, 1), new Step("hotel", true, 1)))
saga(List.of(new Step("flight", true, 1), new Step("hotel", true, 2), new Step("car", false, 1)))
saga(List.of(new Step("mail", true, null), new Step("car", false, 1)))
saga(List.of(new Step("flight", false, 3), new Step("hotel", true, 1)))
saga(List.of())
saga(List.of(new Step("a", true, 1), new Step("b", true, null), new Step("c", true, 1), new Step("d", false, null)))
