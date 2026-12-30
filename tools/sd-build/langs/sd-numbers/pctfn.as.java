//== starter
static int percentile(int[] values, int p) {
    // your code here
    return 0;
}
//== solution
static int percentile(int[] values, int p) {
    int[] ordered = values.clone();
    Arrays.sort(ordered);
    int rank = Math.max(1, (int) Math.ceil(p * ordered.length / 100.0));
    return ordered[rank - 1];
}
//== tests
percentile(new int[] {12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 50)
percentile(new int[] {12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 95)
percentile(new int[] {5, 1, 3}, 99)
percentile(new int[] {7, 9}, 0)
