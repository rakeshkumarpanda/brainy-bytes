// 2.7 Search and typeahead
// Program "quality" in Java, from the Brainy Bytes System Design subject.
// Run it with java quality.java (Java 21 or newer).

// Two versions of a search, one question, and pages that people have judged: 2 = just right, 1 = fine, 0 = wrong.
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;

public class Main {
    static final Map<String, Integer> judged = Map.of("A", 2, "B", 1, "C", 0, "D", 0, "E", 2, "F", 0);

    static long good(List<String> hits) {
        return hits.stream().filter(page -> judged.get(page) > 0).count();
    }

    static double precision(List<String> hits, int k) {
        return (double) good(hits.subList(0, k)) / k;
    }

    static double recall(List<String> hits, int k) {
        return (double) good(hits.subList(0, k)) / judged.values().stream().filter(grade -> grade > 0).count();
    }

    static double log2(double x) {
        return Math.log(x) / Math.log(2);
    }

    static double dcg(List<Integer> grades) {
        double sum = 0;
        for (int place = 1; place <= grades.size(); place++) {
            sum += grades.get(place - 1) / log2(place + 1);     // lower places count less
        }
        return sum;
    }

    static double ndcg(List<String> hits, int k) {
        List<Integer> best = new ArrayList<>(judged.values());
        best.sort(Collections.reverseOrder());
        List<Integer> grades = hits.subList(0, k).stream().map(judged::get).toList();
        return dcg(grades) / dcg(best.subList(0, k));           // 1 is a perfect order
    }

    static void report(String name, List<String> hits) {
        System.out.printf("%s %s precision %.2f  recall %.2f  nDCG %.3f%n", name, hits, precision(hits, 5), recall(hits, 5), ndcg(hits, 5));
    }

    public static void main(String[] args) {
        report("old", List.of("C", "A", "D", "B", "F"));
        report("new", List.of("A", "E", "C", "B", "D"));
    }
}
