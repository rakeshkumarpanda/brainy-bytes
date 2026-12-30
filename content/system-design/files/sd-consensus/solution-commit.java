// 4.4 Consensus, leases and coordination
// Assignment: Vote and commit, the two rules of Raft. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-commit.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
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

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("mayVote(new int[] {1, 1, 2}, new int[] {1, 1, 1, 1})", "false", () -> mayVote(new int[] {1, 1, 2}, new int[] {1, 1, 1, 1}));
        check("mayVote(new int[] {1, 1, 2}, new int[] {1, 1, 2})", "true", () -> mayVote(new int[] {1, 1, 2}, new int[] {1, 1, 2}));
        check("mayVote(new int[] {}, new int[] {})", "true", () -> mayVote(new int[] {}, new int[] {}));
        check("commit(new int[] {1, 1, 2, 2}, new int[] {4, 3, 3, 1, 1}, 2)", "3", () -> commit(new int[] {1, 1, 2, 2}, new int[] {4, 3, 3, 1, 1}, 2));
        check("commit(new int[] {1, 2}, new int[] {2, 2, 2, 1, 1}, 3)", "0", () -> commit(new int[] {1, 2}, new int[] {2, 2, 2, 1, 1}, 3));
        check("commit(new int[] {1, 2, 3}, new int[] {3, 3, 3, 1, 1}, 3)", "3", () -> commit(new int[] {1, 2, 3}, new int[] {3, 3, 3, 1, 1}, 3));
        check("commit(new int[] {1, 1}, new int[] {2, 2, 1, 1}, 1)", "1", () -> commit(new int[] {1, 1}, new int[] {2, 2, 1, 1}, 1));
    }
}
