//== starter
record Part(double a, int copies) {}

static double chain(List<Part> parts) {
    // your code here. Math.round(x * 1_000_000) / 1_000_000.0 leaves 6 decimals
    return 0;
}
//== solution
record Part(double a, int copies) {}

static double chain(List<Part> parts) {
    double total = 1;
    for (Part part : parts) {
        total *= 1 - Math.pow(1 - part.a(), part.copies());
    }
    return Math.round(total * 1_000_000) / 1_000_000.0;
}
//== tests
chain(List.of(new Part(0.999, 1), new Part(0.999, 1), new Part(0.999, 1)))
chain(List.of(new Part(0.99, 2)))
chain(List.of(new Part(0.999, 2), new Part(0.9, 1)))
chain(List.of())
