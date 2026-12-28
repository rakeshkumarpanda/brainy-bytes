//== starter
static Double quantile(double q, List<Integer> bounds, List<Integer> counts) {
    // Math.round(x * 10) / 10.0 rounds to one decimal.
    return null;
}
//== solution
static Double quantile(double q, List<Integer> bounds, List<Integer> counts) {
    double rank = q * counts.get(counts.size() - 1);
    int low = 0, below = 0;
    for (int i = 0; i < counts.size(); i++) {
        int bound = bounds.get(i), n = counts.get(i);
        if (n >= rank && n > 0) {
            double value = low + (bound - low) * (rank - below) / (n - below);
            return Math.round(value * 10) / 10.0;
        }
        low = bound;
        below = n;
    }
    return null;
}
//== tests
quantile(0.99, List.of(25, 50, 100, 500, 1000), List.of(1178, 1180, 1180, 1180, 1200))
quantile(0.5, List.of(100, 200), List.of(50, 100))
quantile(0.75, List.of(100, 200), List.of(50, 100))
quantile(0.5, List.of(100), List.of(0))
quantile(0.1, List.of(10, 20), List.of(100, 100))
