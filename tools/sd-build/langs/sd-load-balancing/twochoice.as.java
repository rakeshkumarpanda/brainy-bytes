//== starter
static int pick(int a, int b, int[] openNow, int[] errors, int penalty) {
    // your code here
    return b;
}
//== solution
static int pick(int a, int b, int[] openNow, int[] errors, int penalty) {
    int scoreA = openNow[a] + errors[a] * penalty;
    int scoreB = openNow[b] + errors[b] * penalty;
    return scoreA <= scoreB ? a : b;
}
//== tests
pick(0, 1, new int[] {3, 5}, new int[] {0, 0}, 10)
pick(0, 1, new int[] {0, 5}, new int[] {2, 0}, 10)
pick(1, 0, new int[] {4, 4}, new int[] {0, 0}, 10)
pick(2, 0, new int[] {1, 9, 0}, new int[] {0, 0, 1}, 0)
