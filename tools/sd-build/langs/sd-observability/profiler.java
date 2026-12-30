//@note A second thread asks for the stack of the first one with getStackTrace. The finished profiler of the JDK is Flight Recorder, which costs less and does not stop the thread at special places only. The function tax runs 1,000 rounds in place of 60, because compiled arithmetic is so quick that it would not appear at all.
//@varies The shares depend on the language and the computer, so they differ a little from run to run. The result is the same, about nine of ten looks find the program in the function that builds the text.
// A sampling profiler in a few lines. A second thread looks 200 times a second at what the first one is doing.
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

public class Main {
    static long tax(int price) {
        long sum = 0;
        for (int i = 0; i < 1000; i++) sum += price * i % 7;
        return sum;
    }

    static String formatLine(int item) {
        String text = "";
        for (int i = 0; i < 400; i++) {
            //@ Each round builds a new text. This is the slow habit.
            text += (char) (65 + (item + i) % 26);                 // builds a text letter by letter, a slow habit
        }
        return text;
    }

    static long report(int items) {
        long total = 0;
        for (int item = 0; item < items; item++) {
            total += tax(item) + formatLine(item).length();
        }
        return total;
    }

    static volatile long result;                                   // Java must not leave out a calculation that nobody uses
    static final Map<String, Integer> seen = new ConcurrentHashMap<>();

    static void look(Thread main) {
        try {
            while (true) {
                //@ 200 looks per second.
                Thread.sleep(5);
                var stack = new ArrayList<String>();
                //@ Java shows us where each thread is at this moment, with all the callers.
                for (var frame : main.getStackTrace()) {
                    if (List.of("tax", "formatLine", "report").contains(frame.getMethodName())) stack.addFirst(frame.getMethodName());
                }
                //@ Only counting, nothing is measured.
                if (!stack.isEmpty()) seen.merge(String.join(" > ", stack), 1, Integer::sum);
            }
        } catch (InterruptedException e) {
            // the work is done
        }
    }

    public static void main(String[] args) throws InterruptedException {
        Thread main = Thread.currentThread();
        var watcher = Thread.ofPlatform().start(() -> look(main));
        long end = System.nanoTime() + 2_000_000_000L;
        while (System.nanoTime() < end) result += report(50);
        watcher.interrupt();
        watcher.join();

        int total = seen.values().stream().mapToInt(n -> n).sum();
        System.out.println("samples: about " + Math.round(total / 100.0) * 100);
        seen.entrySet().stream().sorted(Map.Entry.<String, Integer>comparingByValue().reversed()).forEach(entry ->
            System.out.printf("%4.0f%%  %s%n", 100.0 * entry.getValue() / total, entry.getKey()));
    }
}
