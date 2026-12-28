//== starter
record Row(int key, String value) {}

/** Each row of the answer is a list of the key, the left value and the right value: List.of(1, "a", "x") */
static List<List<Object>> mergeJoin(List<Row> left, List<Row> right) {
    // your code here
    return List.of();
}
//== solution
record Row(int key, String value) {}

/** Each row of the answer is a list of the key, the left value and the right value: List.of(1, "a", "x") */
static List<List<Object>> mergeJoin(List<Row> left, List<Row> right) {
    List<List<Object>> result = new ArrayList<>();
    int i = 0, j = 0;
    while (i < left.size() && j < right.size()) {
        int key = left.get(i).key();
        if (key < right.get(j).key()) {
            i++;
        } else if (key > right.get(j).key()) {
            j++;
        } else {
            List<String> group = new ArrayList<>();
            while (j < right.size() && right.get(j).key() == key) group.add(right.get(j++).value());
            while (i < left.size() && left.get(i).key() == key) {
                String mine = left.get(i++).value();
                for (String value : group) result.add(List.of(key, mine, value));
            }
        }
    }
    return result;
}
//== tests
mergeJoin(List.of(new Row(1, "a"), new Row(2, "b")), List.of(new Row(1, "x"), new Row(3, "z")))
mergeJoin(List.of(new Row(1, "a"), new Row(1, "b")), List.of(new Row(1, "x"), new Row(1, "y")))
mergeJoin(List.of(new Row(2, "a")), List.of(new Row(1, "x"), new Row(2, "y"), new Row(2, "z"), new Row(5, "q")))
mergeJoin(List.of(), List.of(new Row(1, "x")))
mergeJoin(List.of(new Row(1, "a"), new Row(3, "c"), new Row(3, "d")), List.of(new Row(2, "x"), new Row(3, "y")))
