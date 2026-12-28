// 8.12 Design an LLM gateway and the path to the GPU
// Program "alike" in Java, from the Brainy Bytes System Design subject.
// Run it with java alike.java (Java 21 or newer).

// A cache that also answers questions which only look alike. The vectors are word counts, a real one uses a model for them.
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static Map<String, Integer> count(String text) {
        var words = new HashMap<String, Integer>();
        for (String word : text.toLowerCase().split(" ")) words.merge(word, 1, Integer::sum);
        return words;
    }

    static double size(Map<String, Integer> words) {
        double sum = 0;
        for (int n : words.values()) sum += n * n;
        return Math.sqrt(sum);
    }

    static double alike(String a, String b) {                 // 1 for the same words, 0 for nothing in common
        Map<String, Integer> x = count(a), y = count(b);
        double both = 0;
        for (String word : x.keySet()) both += x.get(word) * y.getOrDefault(word, 0);
        return both / (size(x) * size(y));
    }

    public static void main(String[] args) {
        String stored = "how can i cancel my order from monday";
        for (String asked : List.of("how can i cancel my order from monday",
                "how can i cancel the order from monday",
                "how can i cancel my order from friday",
                "how can i change my order from monday",
                "i want to stop a delivery that i bought")) {
            System.out.printf("%.2f  %s%n", alike(stored, asked), asked);
        }
    }
}
