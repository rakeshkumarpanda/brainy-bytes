//== starter
record Step(int stop, int start) {
    public String toString() {
        return "(" + stop + ", " + start + ")";
    }
}

static Step nextStep(int wanted, int surge, int missing, int old, int newReady, int newStarting) {
    // your code here
    return new Step(0, 0);
}
//== solution
record Step(int stop, int start) {
    public String toString() {
        return "(" + stop + ", " + start + ")";
    }
}

static Step nextStep(int wanted, int surge, int missing, int old, int newReady, int newStarting) {
    int stop = Math.max(0, Math.min(old, old + newReady - (wanted - missing)));
    int left = old - stop;
    int fresh = newReady + newStarting;
    int start = Math.min(wanted - fresh, wanted + surge - left - fresh);
    return new Step(stop, Math.max(0, start));
}
//== tests
nextStep(4, 1, 0, 4, 0, 0)
nextStep(4, 1, 0, 4, 0, 1)
nextStep(4, 1, 0, 4, 1, 0)
nextStep(4, 0, 1, 4, 0, 0)
nextStep(4, 1, 0, 1, 4, 0)
