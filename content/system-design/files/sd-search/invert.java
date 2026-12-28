// 2.7 Search and typeahead
// Program "invert" in Java, from the Brainy Bytes System Design subject.
// Run it with java invert.java (Java 21 or newer).

// Build an inverted index from five tiny pages, then answer a question with two words.
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

public class Main {
    static final Set<String> STOP = Set.of("the", "and", "a", "with");

    static List<String> words(String text) {
        List<String> found = new ArrayList<>();
        for (String word : text.toLowerCase().split("[^a-z]+")) {      // small letters, no commas
            if (STOP.contains(word)) continue;
            found.add(word.endsWith("s") ? word.substring(0, word.length() - 1) : word);
        }
        return found;
    }

    record Result(List<Integer> pages, int steps) {}

    static Result both(List<Integer> a, List<Integer> b) {
        int i = 0, j = 0, steps = 0;
        List<Integer> found = new ArrayList<>();
        while (i < a.size() && j < b.size()) {
            steps++;
            int left = a.get(i), right = b.get(j);
            if (left == right) {
                found.add(left);
                i++;
                j++;
            } else if (left < right) {
                i++;                                            // the smaller number cannot be in the other list
            } else {
                j++;
            }
        }
        return new Result(found, steps);
    }

    public static void main(String[] args) {
        List<String> pages = List.of("The red teapot", "Teapots and cups", "A red scarf, very red",
                "Cup with a red lid", "Two small red teapots");
        Map<String, List<Integer>> index = new TreeMap<>();
        for (int number = 1; number <= pages.size(); number++) {
            for (String word : new LinkedHashSet<>(words(pages.get(number - 1)))) {
                index.computeIfAbsent(word, w -> new ArrayList<>()).add(number);   // pages come in order, so every list is sorted
            }
        }
        index.forEach((word, list) -> System.out.printf("%-7s %s%n", word, list));

        List<String> question = words("Red Teapots");
        String first = question.get(0), second = question.get(1);
        Result result = both(index.get(first), index.get(second));
        System.out.println("question: " + first + " + " + second + " -> pages, steps: " + result.pages() + " " + result.steps());
    }
}
