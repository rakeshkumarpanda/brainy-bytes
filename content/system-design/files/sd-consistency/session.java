// 4.3 Consistency: what readers may expect
// Program "session" in Java, from the Brainy Bytes System Design subject.
// Run it with java session.java (Java 21 or newer).

// Two copies that lag. A small token in the hand of the user turns "some day" into a promise.
import java.util.ArrayList;
import java.util.List;

public class Main {
    static class Copy {
        final String name;
        final int lag;
        final List<Integer> log = new ArrayList<>();      // the times of all writes

        Copy(String name, int lag) {
            this.name = name;
            this.lag = lag;
        }

        int version(int now) {
            return (int) log.stream().filter(written -> written + lag <= now).count();
        }
    }

    /** One step of the user. Without a copy it is a write. */
    record Step(int start, Copy copy) {}

    static final Copy fast = new Copy("fast", 10), slow = new Copy("slow", 80);

    static int write(int now) {
        fast.log.add(now);
        slow.log.add(now);
        return fast.log.size();                           // the number of this write
    }

    static String run(boolean withToken) {
        fast.log.clear();
        slow.log.clear();
        int token = 0;
        List<String> out = new ArrayList<>();
        var steps = List.of(new Step(0, null), new Step(20, fast), new Step(30, slow), new Step(50, null), new Step(70, slow), new Step(150, slow));
        for (Step step : steps) {
            Copy copy = step.copy();
            if (copy == null) {
                token = Math.max(token, write(step.start()));
                out.add(step.start() + ": write " + fast.log.size());
                continue;
            }
            int now = step.start();
            while (withToken && copy.version(now) < token) {
                now++;                                    // this copy is too old for me, wait
            }
            int v = copy.version(now);
            token = Math.max(token, v);
            out.add(step.start() + ": " + copy.name + " says " + v + (now > step.start() ? " after " + (now - step.start()) : ""));
        }
        return String.join("   ", out);
    }

    public static void main(String[] args) {
        System.out.println("without: " + run(false));
        System.out.println("token:   " + run(true));
    }
}
