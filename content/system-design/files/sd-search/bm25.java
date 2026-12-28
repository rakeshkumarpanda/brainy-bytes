// 2.7 Search and typeahead
// Program "bm25" in Java, from the Brainy Bytes System Design subject.
// Run it with java bm25.java (Java 21 or newer).

// BM25 by hand: four tiny pages and the question "red teapot".
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Page(String name, List<String> words) {}

    static Page page(String name, String text) {
        return new Page(name, List.of(text.split(" ")));
    }

    static int count(String word, List<String> text) {
        int found = 0;
        for (String w : text) {
            if (w.equals(word)) found++;
        }
        return found;
    }

    public static void main(String[] args) {
        List<Page> pages = List.of(page("A", "red teapot"), page("B", "teapot with red lid and cup"),
                page("C", "red red red scarf"), page("D", "green tea for two"));
        List<String> question = List.of("red", "teapot");
        double k1 = 1.2, b = 0.75;

        int total = pages.size(), length = 0;
        for (Page page : pages) length += page.words().size();
        double average = (double) length / total;

        Map<String, Double> idf = new HashMap<>();
        for (String word : question) {
            int n = 0;                                          // pages that contain the word
            for (Page page : pages) {
                if (page.words().contains(word)) n++;
            }
            idf.put(word, Math.log(1 + (total - n + 0.5) / (n + 0.5)));
            System.out.printf("%-7s in %d of %d pages, weight %.4f%n", word, n, total, idf.get(word));
        }

        for (Page page : pages) {
            int words = page.words().size();
            double size = 1 - b + b * words / average;          // 1 for a page of average length
            double score = 0;
            List<Double> parts = new ArrayList<>();
            for (String word : question) {
                int f = count(word, page.words());
                double part = idf.get(word) * f * (k1 + 1) / (f + k1 * size);
                parts.add(Math.round(part * 1000) / 1000.0);
                score += part;
            }
            System.out.printf("%s: length %d, size factor %.3f, parts %s, score %.3f%n", page.name(), words, size, parts, score);
        }
    }
}
