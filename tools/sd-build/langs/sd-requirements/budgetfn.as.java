//== starter
record Day(int total, int bad) {}

static double budgetLeft(double slo, List<Day> days) {
    // your code here. Math.round(x * 1000) / 1000.0 leaves 3 decimals
    return 0;
}
//== solution
record Day(int total, int bad) {}

static double budgetLeft(double slo, List<Day> days) {
    long total = 0, bad = 0;
    for (Day day : days) {
        total += day.total();
        bad += day.bad();
    }
    if (total == 0) return 1;
    double budget = (1 - slo) * total;
    return Math.round((budget - bad) / budget * 1000) / 1000.0;
}
//== tests
budgetLeft(0.999, List.of(new Day(1000000, 300), new Day(1000000, 200)))
budgetLeft(0.999, List.of(new Day(1000, 3)))
budgetLeft(0.99, List.of(new Day(500, 0), new Day(500, 5)))
budgetLeft(0.999, List.of())
