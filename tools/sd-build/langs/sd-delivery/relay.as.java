//== starter
/** Returns two lists: what is in the log, and what a reader with an inbox has handled. */
static List<List<Integer>> carry(List<Integer> notes, int batch, Set<Integer> crashes) {
    // your code here
    return List.of(List.of(), List.of());
}
//== solution
/** Returns two lists: what is in the log, and what a reader with an inbox has handled. */
static List<List<Integer>> carry(List<Integer> notes, int batch, Set<Integer> crashes) {
    List<Integer> log = new ArrayList<>();
    int first = 0;                                         // the notes before this place are deleted
    for (int round = 1; first < notes.size(); round++) {
        int end = Math.min(first + batch, notes.size());
        log.addAll(notes.subList(first, end));
        if (!crashes.contains(round)) first = end;
    }
    List<Integer> handled = new ArrayList<>();
    Set<Integer> inbox = new HashSet<>();
    for (int event : log) if (inbox.add(event)) handled.add(event);
    return List.of(log, handled);
}
//== tests
carry(List.of(1, 2, 3), 2, Set.of())
carry(List.of(1, 2, 3), 2, Set.of(1))
carry(List.of(1, 2, 3), 3, Set.of(1, 2))
carry(List.of(5, 6), 1, Set.of(2))
carry(List.of(), 2, Set.of(1))
