// 2.7 Search and typeahead
// Program "shards" in Java, from the Brainy Bytes System Design subject.
// Run it with java shards.java (Java 21 or newer).

// One index cut into 5 shards. How much work is page 1 of the results, and how much is page 1,000?
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

public class Main {
    static final int SIZE = 10;                                 // results on one page

    record Page(List<Double> hits, int sent) {}

    // The highest scores of all that was sent.
    static List<Double> largest(List<Double> sent, int count) {
        List<Double> all = new ArrayList<>(sent);
        all.sort(Collections.reverseOrder());
        return all.subList(0, count);
    }

    static Page page(List<List<Double>> shards, int number) {
        int need = number * SIZE;                               // a shard cannot know which of its hits are too low
        List<Double> sent = new ArrayList<>();
        for (List<Double> hits : shards) sent.addAll(hits.subList(0, need));
        return new Page(largest(sent, need).subList(need - SIZE, need), sent.size());
    }

    static Page after(List<List<Double>> shards, double score) {
        List<Double> sent = new ArrayList<>();
        for (List<Double> hits : shards) {
            int from = 0;
            while (hits.get(from) >= score) from++;             // a real shard jumps there
            sent.addAll(hits.subList(from, from + SIZE));
        }
        return new Page(largest(sent, SIZE), sent.size());
    }

    public static void main(String[] args) {
        Random random = new Random(2);
        List<List<Double>> shards = new ArrayList<>();
        List<Double> all = new ArrayList<>();
        for (int s = 0; s < 5; s++) {
            List<Double> scores = new ArrayList<>();
            for (int i = 0; i < 20_000; i++) scores.add(random.nextDouble());
            scores.sort(Collections.reverseOrder());
            shards.add(scores);
            all.addAll(scores);
        }
        List<Double> truth = largest(all, 10_000);
        for (int number : new int[] {1, 10, 1000}) {
            Page p = page(shards, number);
            boolean right = p.hits().equals(truth.subList(number * 10 - 10, number * 10));
            System.out.printf("page %5d: right %b, hits sent by all shards %6d%n", number, right, p.sent());
        }
        double last = page(shards, 999).hits().getLast();
        Page p = after(shards, last);
        System.out.printf("page  1000 with a bookmark: right %b, hits sent %d%n", p.hits().equals(truth.subList(9990, 10_000)), p.sent());
    }
}
