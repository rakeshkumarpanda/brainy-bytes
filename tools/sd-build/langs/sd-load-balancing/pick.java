//@note The open requests of a server are a list of finish times, and removeIf throws out the finished ones. A small loop finds the server with the shortest list, and the sign < lets the first server win a tie.
// The same nine requests, spread over three servers in two ways. Two of the requests are slow.
import java.util.ArrayList;
import java.util.List;

public class Main {
    static final int[] WORK = {900, 50, 50, 900, 50, 50, 50, 50, 50};      // ms each request needs
    static final int GAP = 60;                                             // a new request arrives every 60 ms

    record Placed(int server, int waited) {}

    static List<Placed> spread(String rule) {
        List<List<Integer>> busy = new ArrayList<>();                      // finish times of the open requests of each server
        for (int k = 0; k < 3; k++) busy.add(new ArrayList<>());
        int turn = 0;
        List<Placed> row = new ArrayList<>();
        for (int i = 0; i < WORK.length; i++) {
            int now = i * GAP;
            for (List<Integer> open : busy) open.removeIf(end -> end <= now);      // finished requests leave
            int s = 0;
            if (rule.equals("round robin")) {
                s = turn % 3;
                turn++;
            } else {                                                       // least connections, the first server wins a tie
                for (int k = 1; k < 3; k++) {
                    if (busy.get(k).size() < busy.get(s).size()) s = k;
                }
            }
            int start = now;                                               // each server works on one request at a time
            for (int end : busy.get(s)) start = Math.max(start, end);
            busy.get(s).add(start + WORK[i]);
            row.add(new Placed(s + 1, start - now));
        }
        return row;
    }

    public static void main(String[] args) {
        for (String rule : List.of("round robin", "least connections")) {
            StringBuilder servers = new StringBuilder(), waits = new StringBuilder();
            int total = 0;
            for (Placed p : spread(rule)) {
                servers.append(String.format(" %4d", p.server()));
                waits.append(String.format(" %4d", p.waited()));
                total += p.waited();
            }
            System.out.println(rule);
            System.out.println("  server :" + servers);
            System.out.println("  wait ms:" + waits);
            System.out.println("  total waiting: " + total + " ms");
        }
    }
}
