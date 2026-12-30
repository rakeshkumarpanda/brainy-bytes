//== starter
record Row(int second, int id) {
    public String toString() {
        return "(" + second + ", " + id + ")";
    }
}
// The result: the rows of this page and the cursor for the next one, or null if nothing follows. The tests print it with toString.
record Page(List<Row> rows, Row next) {
    public String toString() {
        return "(" + rows + ", " + next + ")";
    }
}

static Page page(List<Row> rows, int size, Row cursor) {
    // your code here. The cursor is null for the first page
    return new Page(List.of(), new Row(0, 0));
}
//== solution
record Row(int second, int id) {
    public String toString() {
        return "(" + second + ", " + id + ")";
    }
}
// The result: the rows of this page and the cursor for the next one, or null if nothing follows. The tests print it with toString.
record Page(List<Row> rows, Row next) {
    public String toString() {
        return "(" + rows + ", " + next + ")";
    }
}

static Page page(List<Row> rows, int size, Row cursor) {
    Comparator<Row> order = Comparator.comparing(Row::second).thenComparing(Row::id);      // first the second, then the id
    List<Row> behind = new ArrayList<>();
    for (Row row : rows) {
        if (cursor == null || order.compare(row, cursor) < 0) behind.add(row);
    }
    behind.sort(order.reversed());
    if (behind.size() <= size) return new Page(behind, null);
    List<Row> some = behind.subList(0, size);
    return new Page(some, some.get(size - 1));
}
//== tests
page(List.of(new Row(5, 7), new Row(5, 6), new Row(5, 5), new Row(4, 4)), 2, null)
page(List.of(new Row(5, 7), new Row(5, 6), new Row(5, 5), new Row(4, 4)), 2, new Row(5, 6))
page(List.of(new Row(4, 4), new Row(5, 5), new Row(9, 8), new Row(5, 6), new Row(5, 7)), 2, new Row(5, 6))
page(List.of(new Row(1, 1), new Row(2, 2), new Row(3, 3)), 2, null)
page(List.of(new Row(1, 1)), 3, new Row(1, 1))
page(List.of(), 3, null)
