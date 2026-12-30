// 5.4 Batch and stream processing
// Program "windows" in Java, from the Brainy Bytes System Design subject.
// Run it with java windows.java (Java 21 or newer).

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.function.Function;
import java.util.function.IntFunction;

public class Main {
    record Sale(String happened, String arrived, int rupees) {}
    record Session(int from, int to, int rupees) {}

    static final List<Sale> SALES = List.of(
        new Sale("10:01", "10:01", 5), new Sale("10:03", "10:04", 7), new Sale("10:04", "10:12", 9),      // the third came late
        new Sale("10:06", "10:07", 3), new Sale("10:11", "10:13", 4), new Sale("10:13", "10:13", 6));

    static int minutes(String clock) {
        String[] part = clock.split(":");
        return Integer.parseInt(part[0]) * 60 + Integer.parseInt(part[1]);
    }

    static String clock(int m) {
        return String.format("%d:%02d", m / 60, m % 60);
    }

    static List<Integer> tumbling(int t, int size) {
        int start = t - t % size;
        return List.of(start);
    }

    static List<Integer> sliding(int t, int size, int slide) {
        List<Integer> starts = new ArrayList<>();
        for (int start = t - t % slide; start > t - size; start -= slide) starts.add(start);
        return starts;
    }

    static String count(Function<Sale, String> which, IntFunction<List<Integer>> windows) {
        Map<Integer, Integer> total = new TreeMap<>();
        for (Sale sale : SALES) {
            int t = minutes(which.apply(sale));
            for (int start : windows.apply(t)) total.merge(start, sale.rupees(), Integer::sum);
        }
        List<String> parts = new ArrayList<>();
        total.forEach((start, rupees) -> parts.add(clock(start) + " " + rupees));
        return String.join("  ", parts);
    }

    /** A session ends when nothing happens for longer than the gap. */
    static String sessions(int gap) {
        List<Session> found = new ArrayList<>();
        List<Sale> sales = new ArrayList<>(SALES);
        sales.sort(Comparator.comparing(sale -> minutes(sale.happened())));
        for (Sale sale : sales) {
            int t = minutes(sale.happened());
            if (!found.isEmpty() && t - found.getLast().to() <= gap) {
                Session last = found.removeLast();
                found.add(new Session(last.from(), t, last.rupees() + sale.rupees()));
            } else {
                found.add(new Session(t, t, sale.rupees()));
            }
        }
        List<String> parts = new ArrayList<>();
        for (Session s : found) parts.add(clock(s.from()) + " to " + clock(s.to()) + " " + s.rupees());
        return String.join("  ", parts);
    }

    public static void main(String[] args) {
        System.out.println("5 minutes, by arrival:    " + count(Sale::arrived, t -> tumbling(t, 5)));
        System.out.println("5 minutes, by event time: " + count(Sale::happened, t -> tumbling(t, 5)));
        System.out.println("10 minutes, every 5:      " + count(Sale::happened, t -> sliding(t, 10, 5)));
        System.out.println("sessions, gap 2 minutes:  " + sessions(2));
    }
}
