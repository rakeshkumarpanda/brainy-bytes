//== starter
record State(boolean started, boolean stuck, boolean database, boolean leaving) {}

static int probe(String kind, State state) {
    // your code here
    return 0;
}
//== solution
record State(boolean started, boolean stuck, boolean database, boolean leaving) {}

static int probe(String kind, State state) {
    boolean ok = kind.equals("live") ? !state.stuck() : state.started() && !state.stuck() && !state.leaving();
    return ok ? 200 : 503;
}
//== tests
probe("live", new State(true, false, false, false))
probe("live", new State(true, true, true, false))
probe("ready", new State(false, false, true, false))
probe("ready", new State(true, false, false, false))
probe("ready", new State(true, false, true, true))
