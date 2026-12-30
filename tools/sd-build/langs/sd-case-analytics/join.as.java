//== starter
record Part(int count, int sum, int max, List<Integer> boxes) {}

record Result(double average, int largest, int p95) {
    public String toString() { return "(" + average + ", " + largest + ", " + p95 + ")"; }
}

static Result join(List<Part> parts) {
    // your code here
    return new Result(0, 0, 0);
}
//== solution
record Part(int count, int sum, int max, List<Integer> boxes) {}

record Result(double average, int largest, int p95) {
    public String toString() { return "(" + average + ", " + largest + ", " + p95 + ")"; }
}

static Result join(List<Part> parts) {
    int[] edges = {10, 50, 100, 500, 1000}, boxes = new int[5];
    int count = 0, largest = 0;
    double sum = 0;
    for (Part part : parts) {
        count += part.count();
        sum += part.sum();
        largest = Math.max(largest, part.max());
        for (int i = 0; i < boxes.length; i++) boxes[i] += part.boxes().get(i);
    }
    int box = 0;
    while (boxes[box] * 100 < 95 * count) box++;
    return new Result(Math.round(sum / count * 10) / 10.0, largest, edges[box]);
}
//== tests
join(List.of(new Part(900, 36000, 90, List.of(0, 800, 900, 900, 900)), new Part(100, 24000, 700, List.of(0, 0, 0, 90, 100))))
join(List.of(new Part(10, 50, 9, List.of(10, 10, 10, 10, 10))))
join(List.of(new Part(0, 0, 0, List.of(0, 0, 0, 0, 0)), new Part(4, 1000, 400, List.of(0, 1, 2, 4, 4))))
