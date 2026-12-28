// Four servers, one of them broken. It answers every request with an error, and it does so very quickly.
import java.util.ArrayDeque;
import java.util.Comparator;
import java.util.List;
import java.util.Queue;
import java.util.stream.Stream;

public class Main {
    static int simulate(String rule, boolean eject) {
        // finish times of the open requests on each server
        List<Queue<Integer>> busy = Stream.generate(() -> (Queue<Integer>) new ArrayDeque<Integer>()).limit(4).toList();
        int strikes = 0, errors = 0, turn = 0;
        boolean out = false;                       // has the broken server been taken out
        for (int i = 0; i < 2000; i++) {
            int now = i * 5;                       // a request arrives every 5 ms
            //@ Finished requests leave, so the queue holds only the open ones.
            for (var open : busy) open.removeIf(end -> end <= now);
            List<Integer> pool = out ? List.of(0, 1, 2) : List.of(0, 1, 2, 3);
            int s;
            if (rule.equals("round robin")) {
                s = pool.get(turn % pool.size());
                turn++;
            } else {
                //@ Least connections: the server with the fewest open requests. The first one wins a tie.
                s = pool.stream().min(Comparator.comparing(k -> busy.get(k).size())).orElseThrow();
            }
            if (s == 3) {                          // the broken one: an error after 2 ms
                //@ The broken server is free again after 2 ms.
                busy.get(s).add(now + 2);
                errors++;
                strikes++;
                //@ The balancer counts the errors and takes the server out after five.
                if (eject && strikes == 5) out = true;      // five errors in a row
            } else {                               // a healthy one: a good answer after 100 ms
                //@ A good answer keeps the server busy for 100 ms.
                busy.get(s).add(now + 100);
            }
        }
        return errors;
    }

    public static void main(String[] args) {
        for (String rule : List.of("round robin", "least connections")) {
            System.out.printf("%-18s %3.0f%% of the users get an error%n", rule, simulate(rule, false) / 2000.0 * 100);
        }
        System.out.println("least connections, server removed after 5 errors: " + simulate("least connections", true) + " errors in total");
    }
}
