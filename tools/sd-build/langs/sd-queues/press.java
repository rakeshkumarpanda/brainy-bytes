//@note The queue is an ArrayDeque, which adds at one end and takes from the other. Java has no default values for parameters, so the numbers of this minute are constants.
// Too much work, for ever. A queue without a limit against a queue with one.
import java.util.ArrayDeque;
import java.util.Queue;

public class Main {
    static final int SECONDS = 60, ARRIVE = 12, CAPACITY = 10, PATIENCE = 5;

    record Result(int good, int late, int refused, int waiting) {}

    static Result run(int limit) {
        Queue<Integer> queue = new ArrayDeque<>();
        int good = 0, late = 0, refused = 0;
        for (int now = 0; now < SECONDS; now++) {
            for (int i = 0; i < ARRIVE; i++) {
                if (limit > 0 && queue.size() >= limit) {
                    refused++;                        // an honest and immediate no
                } else {
                    queue.add(now);                   // remember when it came
                }
            }
            for (int i = 0; i < CAPACITY && !queue.isEmpty(); i++) {
                int came = queue.remove();
                if (now - came <= PATIENCE) {
                    good++;
                } else {
                    late++;                           // work for somebody who has left
                }
            }
        }
        return new Result(good, late, refused, queue.size());
    }

    public static void main(String[] args) {
        System.out.println("limit    in time   too late   refused   still waiting");
        for (int limit : new int[] {0, 200, 50, 10}) {
            Result r = run(limit);
            System.out.printf("%5s  %8d %10d %9d %15d%n", limit == 0 ? "none" : limit, r.good(), r.late(), r.refused(), r.waiting());
        }
    }
}
