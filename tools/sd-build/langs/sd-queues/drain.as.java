//== starter
static List<Integer> drain(int[] arrivals, int capacity) {
    // your code here. Return a list of two numbers: the largest number of jobs, then the minutes
    return List.of(0, 0);
}
//== solution
static List<Integer> drain(int[] arrivals, int capacity) {
    int waiting = 0, largest = 0, minutes = 0;
    for (int arrive : arrivals) {
        waiting = Math.max(0, waiting + arrive - capacity);
        largest = Math.max(largest, waiting);
        if (waiting > 0) minutes++;
    }
    return List.of(largest, minutes);
}
//== tests
drain(new int[] {40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40}, 100)
drain(new int[] {10, 10}, 10)
drain(new int[] {5, 5, 5}, 4)
drain(new int[] {}, 5)
drain(new int[] {2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1}, 4)
