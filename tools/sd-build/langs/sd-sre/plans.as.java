//== starter
record Write(int plan, String action) {}

// the active plan and the sorted list of the deleted ones
record Result(int active, List<Integer> deleted) {
    @Override public String toString() { return "(" + active + ", " + deleted + ")"; }
}

static Result apply(List<Write> writes) {
    // your code here
    return new Result(-1, List.of());
}
//== solution
record Write(int plan, String action) {}

// the active plan and the sorted list of the deleted ones
record Result(int active, List<Integer> deleted) {
    @Override public String toString() { return "(" + active + ", " + deleted + ")"; }
}

static Result apply(List<Write> writes) {
    int active = 0;
    Set<Integer> known = new HashSet<>();
    Set<Integer> deleted = new TreeSet<>();           // a TreeSet keeps its numbers sorted
    for (Write write : writes) {
        if (write.action().equals("set")) {
            known.add(write.plan());
            active = Math.max(active, write.plan());
        } else {
            for (int plan : List.copyOf(known)) {
                if (plan < write.plan() && plan != active) {
                    known.remove(plan);
                    deleted.add(plan);
                }
            }
        }
    }
    return new Result(active, new ArrayList<>(deleted));
}
//== tests
apply(List.of(new Write(1, "set"), new Write(4, "set"), new Write(2, "set"), new Write(4, "clean")))
apply(List.of(new Write(1, "set"), new Write(3, "clean")))
apply(List.of(new Write(2, "set"), new Write(1, "set")))
apply(List.of())
apply(List.of(new Write(1, "set"), new Write(2, "set"), new Write(3, "set"), new Write(3, "clean"), new Write(5, "set"), new Write(5, "clean")))
