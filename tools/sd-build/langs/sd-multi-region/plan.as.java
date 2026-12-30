//== starter
record Way(int backup, int reached) {
    @Override public String toString() { return "(" + backup + ", " + reached + ")"; }
}

static Way wayBack(List<Integer> backups, Integer gap, int mistake) {
    // your code here. gap is null if the log is complete
    return new Way(-1, -1);
}
//== solution
record Way(int backup, int reached) {
    @Override public String toString() { return "(" + backup + ", " + reached + ")"; }
}

static Way wayBack(List<Integer> backups, Integer gap, int mistake) {
    int target = mistake - 1;
    List<Integer> usable = backups.stream().filter(b -> b <= target).toList();
    if (usable.isEmpty()) return null;
    int base = Collections.max(usable);
    if (gap != null && base <= gap && gap < target) return new Way(base, gap);
    return new Way(base, target);
}
//== tests
wayBack(List.of(0, 1440), null, 2000)
wayBack(List.of(0, 1440), 1700, 2000)
wayBack(List.of(0, 1440), 900, 2000)
wayBack(List.of(0, 1440), null, 1440)
wayBack(List.of(500), null, 300)
