// 2.7 Search and typeahead
// Program "trie" in Java, from the Brainy Bytes System Design subject.
// Run it with java trie.java (Java 21 or newer).

// A trie for suggestions. Every node keeps the best three completions below it.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Entry(String word, int count) {}

    static class Node {
        Map<Character, Node> next = new HashMap<>();
        List<Entry> best = new ArrayList<>();
    }

    static class Trie {
        final Node root = new Node();
        int nodes = 1;

        void add(String word, int count) {
            Node node = root;
            for (char letter : word.toCharArray()) {
                if (!node.next.containsKey(letter)) {
                    node.next.put(letter, new Node());
                    nodes++;
                }
                node = node.next.get(letter);
                node.best.add(new Entry(word, count));
                node.best.sort(Comparator.comparing((Entry e) -> -e.count()).thenComparing(Entry::word));      // most wanted first, then by name
                if (node.best.size() > 3) node.best.removeLast();
            }
        }

        List<String> suggest(String prefix) {
            Node node = root;
            for (char letter : prefix.toCharArray()) {
                node = node.next.get(letter);
                if (node == null) return List.of();
            }
            return node.best.stream().map(Entry::word).toList();
        }
    }

    public static void main(String[] args) {
        List<Entry> words = List.of(new Entry("tea", 90), new Entry("teapot", 60), new Entry("teacher", 80),
                new Entry("team", 95), new Entry("ten", 40), new Entry("toy", 70));
        Trie trie = new Trie();
        int letters = 0;
        for (Entry entry : words) {
            trie.add(entry.word(), entry.count());
            letters += entry.word().length();
        }
        System.out.println("letters in all words: " + letters + "  nodes: " + trie.nodes);
        for (String prefix : List.of("t", "te", "tea", "teap", "x")) {
            System.out.printf("%-5s %s%n", prefix, trie.suggest(prefix));
        }
    }
}
