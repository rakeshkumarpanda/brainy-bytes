//== starter
record Answer(int version, int calls) {
    public String toString() {
        return "(" + version + ", " + calls + ")";
    }
}

static Answer firstBad(int n, IntPredicate isBad) {
    // your code here. isBad.test(5) asks about version 5
    return new Answer(0, 0);
}
//== solution
record Answer(int version, int calls) {
    public String toString() {
        return "(" + version + ", " + calls + ")";
    }
}

static Answer firstBad(int n, IntPredicate isBad) {
    int low = 1, high = n + 1, calls = 0;
    while (low < high) {
        int middle = (low + high) / 2;
        calls++;
        if (isBad.test(middle)) high = middle;
        else low = middle + 1;
    }
    return new Answer(low <= n ? low : 0, calls);
}
//== tests
firstBad(8, v -> v >= 6)
firstBad(1000, v -> v >= 731)
firstBad(8, v -> false)
firstBad(8, v -> true)
firstBad(1, v -> true)
