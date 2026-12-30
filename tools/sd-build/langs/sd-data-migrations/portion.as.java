//== starter
static class Row {
    final int id;
    final String name;
    String full;                       // null if the new column is empty

    Row(int id, String name, String full) {
        this.id = id;
        this.name = name;
        this.full = full;
    }
}

// last is null if there are no more rows
record Portion(int filled, Integer last) {
    @Override public String toString() { return "(" + filled + ", " + last + ")"; }
}

// the last test runs a portion and then looks at the first row
static List<Object> withFirst(List<Row> rows, int last, int size) {
    return List.of(portion(rows, last, size), rows.get(0).full);
}

static Portion portion(List<Row> rows, int last, int size) {
    // your code here
    return new Portion(-1, null);
}
//== solution
static class Row {
    final int id;
    final String name;
    String full;                       // null if the new column is empty

    Row(int id, String name, String full) {
        this.id = id;
        this.name = name;
        this.full = full;
    }
}

// last is null if there are no more rows
record Portion(int filled, Integer last) {
    @Override public String toString() { return "(" + filled + ", " + last + ")"; }
}

// the last test runs a portion and then looks at the first row
static List<Object> withFirst(List<Row> rows, int last, int size) {
    return List.of(portion(rows, last, size), rows.get(0).full);
}

static Portion portion(List<Row> rows, int last, int size) {
    List<Row> part = rows.stream().filter(row -> row.id > last).limit(size).toList();
    if (part.isEmpty()) return new Portion(0, null);
    int filled = 0;
    for (Row row : part) {
        if (row.full == null) {
            row.full = row.name;
            filled++;
        }
    }
    return new Portion(filled, part.get(part.size() - 1).id);
}
//== tests
portion(List.of(new Row(1, "a", null), new Row(4, "b", null), new Row(9, "c", null)), 0, 2)
portion(List.of(new Row(1, "a", "A new"), new Row(4, "b", null)), 0, 2)
portion(List.of(new Row(1, "a", "x"), new Row(4, "b", "y"), new Row(9, "c", null)), 0, 2)
portion(List.of(new Row(1, "a", null)), 1, 2)
withFirst(List.of(new Row(3, "old", "Asha")), 0, 5)
