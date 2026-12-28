//== starter
record Hit(int score, int page) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "(" + score + ", " + page + ")";
    }
}

static List<Hit> nextPage(List<List<Hit>> shards, int size, Hit after) {
    // your code here. after is null for the first page
    return List.of(new Hit(0, 0));
}
//== solution
record Hit(int score, int page) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "(" + score + ", " + page + ")";
    }
}

static List<Hit> nextPage(List<List<Hit>> shards, int size, Hit after) {
    // negative: a stands before b, positive: a stands behind b
    Comparator<Hit> order = (a, b) -> a.score() != b.score() ? b.score() - a.score() : a.page() - b.page();
    List<Hit> sent = new ArrayList<>();
    for (List<Hit> hits : shards) {
        int taken = 0;
        for (Hit hit : hits) {
            if (taken == size) break;
            if (after == null || order.compare(hit, after) > 0) {
                sent.add(hit);
                taken++;
            }
        }
    }
    sent.sort(order);
    return sent.subList(0, Math.min(size, sent.size()));
}
//== tests
nextPage(List.of(List.of(new Hit(9, 1), new Hit(5, 4)), List.of(new Hit(8, 2), new Hit(7, 3))), 2, null)
nextPage(List.of(List.of(new Hit(9, 1), new Hit(5, 4)), List.of(new Hit(8, 2), new Hit(7, 3))), 2, new Hit(8, 2))
nextPage(List.of(List.of(new Hit(5, 1), new Hit(5, 3)), List.of(new Hit(5, 2), new Hit(4, 9))), 2, new Hit(5, 1))
nextPage(List.of(List.of(), List.of(new Hit(1, 7))), 5, null)
nextPage(List.of(List.of(new Hit(3, 1))), 2, new Hit(3, 1))
