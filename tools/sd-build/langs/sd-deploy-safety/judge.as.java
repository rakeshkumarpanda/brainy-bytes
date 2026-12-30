//== starter
record Counts(int requests, int errors) {}

static String judge(Counts canary, Counts control, int enough) {
    // your code here
    return null;
}
//== solution
record Counts(int requests, int errors) {}

static String judge(Counts canary, Counts control, int enough) {
    if (canary.requests() < enough) return "wait";
    double expected = (double) canary.requests() * control.errors() / control.requests();
    double limit = Math.max(expected + 3 * Math.sqrt(expected), expected + 2);     // both limits must be passed
    return canary.errors() > limit ? "back" : "go on";
}
//== tests
judge(new Counts(100, 9), new Counts(2000, 10), 500)
judge(new Counts(1800, 20), new Counts(34200, 171), 500)
judge(new Counts(1800, 15), new Counts(34200, 171), 500)
judge(new Counts(1000, 2), new Counts(20000, 0), 500)
judge(new Counts(1000, 3), new Counts(20000, 0), 500)
