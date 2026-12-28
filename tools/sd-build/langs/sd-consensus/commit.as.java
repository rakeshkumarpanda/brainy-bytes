//== starter
static boolean mayVote(int[] voter, int[] candidate) {
    // your code here
    return true;
}

static int commit(int[] leader, int[] stored, int term) {
    // your code here
    return 0;
}
//== solution
static int lastTerm(int[] log) {
    return log.length == 0 ? 0 : log[log.length - 1];
}

static boolean mayVote(int[] voter, int[] candidate) {
    int mine = lastTerm(voter), yours = lastTerm(candidate);
    return mine == yours ? candidate.length >= voter.length : yours > mine;
}

static int commit(int[] leader, int[] stored, int term) {
    int need = stored.length / 2 + 1;
    for (int position = leader.length; position > 0; position--) {
        int copies = 0;
        for (int s : stored) if (s >= position) copies++;
        if (copies >= need && leader[position - 1] == term) return position;
    }
    return 0;
}
//== tests
mayVote(new int[] {1, 1, 2}, new int[] {1, 1, 1, 1})
mayVote(new int[] {1, 1, 2}, new int[] {1, 1, 2})
mayVote(new int[] {}, new int[] {})
commit(new int[] {1, 1, 2, 2}, new int[] {4, 3, 3, 1, 1}, 2)
commit(new int[] {1, 2}, new int[] {2, 2, 2, 1, 1}, 3)
commit(new int[] {1, 2, 3}, new int[] {3, 3, 3, 1, 1}, 3)
commit(new int[] {1, 1}, new int[] {2, 2, 1, 1}, 1)
