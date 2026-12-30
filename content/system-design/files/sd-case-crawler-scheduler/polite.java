// 8.9 Design a web crawler and a job scheduler
// Program "polite" in Java, from the Brainy Bytes System Design subject.
// Run it with java polite.java (Java 21 or newer).

// Twelve pages on four sites. One fetch takes 1 second, and a site may be asked again only after 10 seconds.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;

public class Main {
    static final int FETCH = 1, GAP = 10;

    record Turn(int ready, String site) {}

    public static void main(String[] args) {
        Map<String, Integer> pages = new LinkedHashMap<>();
        pages.put("big", 6);
        pages.put("news", 3);
        pages.put("blog", 2);
        pages.put("shop", 1);

        // One line for all: take the next address, and wait if its site needs a rest.
        int now = 0;
        Map<String, Integer> rested = new HashMap<>();
        for (String site : pages.keySet()) {
            for (int i = 0; i < pages.get(site); i++) {
                now = Math.max(now, rested.getOrDefault(site, 0));
                rested.put(site, now + GAP);
                now += FETCH;
            }
        }
        System.out.println("one line for all:      " + now + " seconds");

        // One line for each site, and a heap that knows which site may be asked first.
        Map<String, Integer> left = new HashMap<>(pages);
        PriorityQueue<Turn> heap = new PriorityQueue<>(Comparator.comparing(Turn::ready).thenComparing(Turn::site));
        for (String site : pages.keySet()) heap.add(new Turn(0, site));
        List<String> order = new ArrayList<>();
        now = 0;
        while (!heap.isEmpty()) {
            Turn turn = heap.poll();
            String site = turn.site();
            now = Math.max(now, turn.ready());
            order.add(site);
            left.merge(site, -1, Integer::sum);
            if (left.get(site) > 0) heap.add(new Turn(now + GAP, site));
            now += FETCH;
        }
        System.out.println("one line for each site: " + now + " seconds");
        System.out.println("order: " + String.join(" ", order));
    }
}
