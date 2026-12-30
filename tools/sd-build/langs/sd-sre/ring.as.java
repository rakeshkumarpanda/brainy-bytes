//== starter
// The tests build their lists with this: n minutes with the share a, then m minutes with the share b.
static List<Double> minutes(int n, double a, int m, double b) {
    List<Double> all = new ArrayList<>(Collections.nCopies(n, a));
    all.addAll(Collections.nCopies(m, b));
    return all;
}

static Boolean rings(List<Double> errors, double slo, int longWindow, int shortWindow, double limit) {
    // your code here. long and short are words of Java itself, so the two windows have longer names
    return null;
}
//== solution
// The tests build their lists with this: n minutes with the share a, then m minutes with the share b.
static List<Double> minutes(int n, double a, int m, double b) {
    List<Double> all = new ArrayList<>(Collections.nCopies(n, a));
    all.addAll(Collections.nCopies(m, b));
    return all;
}

static double burn(List<Double> errors, int window, double budget) {
    double sum = 0;
    for (double share : errors.subList(Math.max(0, errors.size() - window), errors.size())) {
        sum += share;
    }
    return sum / window / budget;
}

static Boolean rings(List<Double> errors, double slo, int longWindow, int shortWindow, double limit) {
    double budget = 1 - slo;
    return burn(errors, longWindow, budget) >= limit - 1e-9
            && burn(errors, shortWindow, budget) >= limit - 1e-9;
}
//== tests
rings(minutes(50, 0.0, 10, 1.0), 0.999, 60, 5, 14.4)
rings(minutes(10, 1.0, 5, 0.0), 0.999, 60, 5, 14.4)
rings(Collections.nCopies(30, 0.02), 0.999, 60, 5, 14.4)
rings(Collections.nCopies(44, 0.02), 0.999, 60, 5, 14.4)
rings(Collections.nCopies(60, 0.02), 0.99, 60, 5, 14.4)
