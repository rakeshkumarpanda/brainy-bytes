//== starter
// a pair of the chosen sizes and the time that the film stood still
record Result(List<Double> chosen, double still) {
    public String toString() { return "(" + chosen + ", " + still + ")"; }
}

static Result player(double[] line, double[] sizes) {
    // your code here
    return new Result(List.of(), 0);
}
//== solution
// a pair of the chosen sizes and the time that the film stood still
record Result(List<Double> chosen, double still) {
    public String toString() { return "(" + chosen + ", " + still + ")"; }
}

static Result player(double[] line, double[] sizes) {
    List<Double> chosen = new ArrayList<>();
    double still = 0, buffer = 0;
    double smallest = Arrays.stream(sizes).min().getAsDouble();
    for (int n = 0; n < line.length; n++) {
        double size = smallest;
        for (double s : sizes) {
            if (n > 0 && s <= 0.8 * line[n - 1]) size = Math.max(size, s);
        }
        chosen.add(size);
        if (n > 0) {
            double load = 4 * size / line[n];
            still += Math.max(0, load - buffer);
            buffer = Math.max(0, buffer - load);
        }
        buffer += 4;
    }
    return new Result(chosen, Math.round(still * 10) / 10.0);
}
//== tests
player(new double[] {7, 7, 1}, new double[] {1, 2.5, 5})
player(new double[] {5, 5, 2, 1}, new double[] {1, 2.5, 5})
player(new double[] {1, 1, 1}, new double[] {2, 4})
