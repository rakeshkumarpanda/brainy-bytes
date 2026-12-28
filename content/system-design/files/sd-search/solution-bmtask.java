// 2.7 Search and typeahead
// Assignment: Write BM25 and sort the pages. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-bmtask.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Hit(int page, double score) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "(" + page + ", " + score + ")";
    }
}

static List<Hit> search(List<String> pages, String question, double k1, double b) {
    int total = pages.size(), length = 0;
    List<List<String>> texts = new ArrayList<>();
    for (String page : pages) {
        List<String> text = List.of(page.split(" "));
        texts.add(text);
        length += text.size();
    }
    double average = (double) length / Math.max(total, 1);
    double[] scores = new double[total];
    for (String word : new LinkedHashSet<>(Arrays.asList(question.split(" ")))) {   // a set, so every word counts once
        int n = 0;
        for (List<String> text : texts) {
            if (text.contains(word)) n++;
        }
        double idf = Math.log(1 + (total - n + 0.5) / (n + 0.5));
        for (int i = 0; i < total; i++) {
            int f = Collections.frequency(texts.get(i), word);
            if (f == 0) continue;
            double size = 1 - b + b * texts.get(i).size() / average;
            scores[i] += idf * f * (k1 + 1) / (f + k1 * size);
        }
    }
    List<Hit> hits = new ArrayList<>();
    for (int i = 0; i < total; i++) {
        if (scores[i] > 0) hits.add(new Hit(i, Math.round(scores[i] * 1000) / 1000.0));
    }
    // the hits are in the order of their positions, and sort keeps this order for equal scores
    hits.sort(Comparator.comparingDouble(h -> -h.score()));
    return hits;
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("search(List.of(\"red teapot\", \"teapot with red lid and cup\", \"red red red scarf\", \"green tea for two\"), \"red teapot\", 1.2, 0.75)", "[(0, 1.32), (1, 0.872), (2, 0.56)]", () -> search(List.of("red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"), "red teapot", 1.2, 0.75));
        check("search(List.of(\"a b\", \"a b\"), \"b b\", 1.2, 0.75)", "[(0, 0.182), (1, 0.182)]", () -> search(List.of("a b", "a b"), "b b", 1.2, 0.75));
        check("search(List.of(\"a a a\", \"a b c\"), \"a\", 0, 0.75)", "[(0, 0.182), (1, 0.182)]", () -> search(List.of("a a a", "a b c"), "a", 0, 0.75));
        check("search(List.of(\"x y\"), \"z\", 1.2, 0.75)", "[]", () -> search(List.of("x y"), "z", 1.2, 0.75));
        check("search(List.of(), \"red\", 1.2, 0.75)", "[]", () -> search(List.of(), "red", 1.2, 0.75));
    }
}
