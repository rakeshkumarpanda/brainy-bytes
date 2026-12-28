//== starter
record Cell(int i, int j) {
    @Override public String toString() { return "(" + i + ", " + j + ")"; }
}

static List<Cell> cells(int x, int y, int r, int size) {
    // your code here
    return List.of(new Cell(x / size, y / size));
}
//== solution
record Cell(int i, int j) {
    @Override public String toString() { return "(" + i + ", " + j + ")"; }
}

static List<Cell> cells(int x, int y, int r, int size) {
    int left = Math.max(0, x - r) / size, right = (x + r) / size;
    int low = Math.max(0, y - r) / size, high = (y + r) / size;
    List<Cell> out = new ArrayList<>();
    for (int i = left; i <= right; i++) {
        for (int j = low; j <= high; j++) out.add(new Cell(i, j));
    }
    return out;
}
//== tests
cells(49, 45, 15, 25)
cells(12, 12, 5, 25)
cells(49, 45, 25, 10).size()
cells(2, 2, 5, 25)
