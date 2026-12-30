//== starter
/** Every letter of reads and writes is the name of a row. */
record Transaction(String reads, String writes) {}

static List<Integer> order(Transaction... transactions) {
    // your code here. Return null if there is no order
    List<Integer> result = new ArrayList<>();
    for (int i = 0; i < transactions.length; i++) result.add(i);
    return result;
}
//== solution
/** Every letter of reads and writes is the name of a row. */
record Transaction(String reads, String writes) {}

static boolean share(String a, String b) {
    for (char row : a.toCharArray()) {
        if (b.indexOf(row) >= 0) return true;
    }
    return false;
}

static List<Integer> order(Transaction... transactions) {
    int n = transactions.length;
    List<Set<Integer>> before = new ArrayList<>();            // who must run before each one
    for (int i = 0; i < n; i++) before.add(new HashSet<>());
    for (int a = 0; a < n; a++) {
        for (int b = 0; b < n; b++) {
            if (a == b) continue;
            if (share(transactions[a].writes(), transactions[b].writes())) return null;
            if (share(transactions[a].reads(), transactions[b].writes())) before.get(b).add(a);
        }
    }
    List<Integer> result = new ArrayList<>();
    while (result.size() < n) {
        int next = 0;
        while (next < n && (result.contains(next) || !result.containsAll(before.get(next)))) next++;
        if (next == n) return null;                           // everybody waits for somebody else: a circle
        result.add(next);
    }
    return result;
}
//== tests
order(new Transaction("xy", "x"), new Transaction("xy", "y"))
order(new Transaction("y", "a"), new Transaction("z", "y"), new Transaction("", "z"))
order(new Transaction("", "z"), new Transaction("z", "y"), new Transaction("y", "a"))
order(new Transaction("a", "a"), new Transaction("b", "b"))
order(new Transaction("", "x"), new Transaction("", "x"))
order(new Transaction("b", "a"), new Transaction("c", "b"), new Transaction("a", "c"))
