//== starter
record Place(String name, boolean canChange, boolean encrypted) {}

record Action(String name, String what) {
    public String toString() {
        return "(" + name + ", " + what + ")";
    }
}

record Plan(List<Action> actions, int days) {
    public String toString() {
        return "(" + actions + ", " + days + ")";
    }
}

static Plan plan(List<Place> places, int keyBackupDays) {
    // your code here
    return new Plan(List.of(), -1);
}
//== solution
record Place(String name, boolean canChange, boolean encrypted) {}

record Action(String name, String what) {
    public String toString() {
        return "(" + name + ", " + what + ")";
    }
}

record Plan(List<Action> actions, int days) {
    public String toString() {
        return "(" + actions + ", " + days + ")";
    }
}

static Plan plan(List<Place> places, int keyBackupDays) {
    var actions = new ArrayList<Action>();
    int days = 0;
    for (var place : places) {
        String what = place.canChange() ? "delete" : place.encrypted() ? "shred" : "wait";
        if (what.equals("shred")) days = keyBackupDays;
        actions.add(new Action(place.name(), what));
    }
    return new Plan(actions, days);
}
//== tests
plan(List.of(new Place("database", true, true), new Place("event log", false, true), new Place("search", true, false), new Place("old archive", false, false)), 7)
plan(List.of(new Place("database", true, false)), 7)
plan(List.of(), 7)
plan(List.of(new Place("backup", false, true)), 0)
