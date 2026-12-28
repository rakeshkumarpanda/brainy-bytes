// 2.7 Search and typeahead
// Program "segments" in Java, from the Brainy Bytes System Design subject.
// Run it with java segments.java (Java 21 or newer).

// A tiny index made of segments that never change. New pages wait in a buffer until a refresh.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

public class Main {
    static class Index {
        Map<Integer, String[]> buffer = new TreeMap<>();        // sorted by the number of the page
        List<Map<String, List<Integer>>> segments = new ArrayList<>();
        Set<Integer> deleted = new HashSet<>();
        int next = 0;

        int add(String text) {
            buffer.put(next, text.split(" "));
            return next++;
        }

        void delete(int page) {
            buffer.remove(page);
            deleted.add(page);                                  // the segments stay as they are
        }

        void refresh() {
            if (buffer.isEmpty()) return;
            Map<String, List<Integer>> lists = new HashMap<>();
            for (int page : buffer.keySet()) {
                for (String word : new HashSet<>(List.of(buffer.get(page)))) {
                    lists.computeIfAbsent(word, w -> new ArrayList<>()).add(page);
                }
            }
            segments.add(lists);                                // written once, never changed again
            buffer = new TreeMap<>();
        }

        void merge() {
            Map<String, List<Integer>> together = new HashMap<>();
            for (Map<String, List<Integer>> lists : segments) { // old to new, so the lists stay sorted
                for (String word : lists.keySet()) {
                    List<Integer> alive = together.computeIfAbsent(word, w -> new ArrayList<>());
                    for (int page : lists.get(word)) {
                        if (!deleted.contains(page)) alive.add(page);
                    }
                }
            }
            segments = new ArrayList<>(List.of(together));
            deleted = new HashSet<>();
        }

        List<Integer> search(String word) {
            List<Integer> found = new ArrayList<>();
            for (Map<String, List<Integer>> lists : segments) {
                for (int page : lists.getOrDefault(word, List.of())) {
                    if (!deleted.contains(page)) found.add(page);
                }
            }
            return found;
        }

        void show(String what) {
            int size = 0;
            for (Map<String, List<Integer>> lists : segments) {
                for (List<Integer> pages : lists.values()) size += pages.size();
            }
            System.out.printf("%-26s teapot: %-13s segments %d, entries %d, deleted %d%n", what, search("teapot"), segments.size(), size, deleted.size());
        }
    }

    public static void main(String[] args) {
        Index index = new Index();
        index.add("red teapot");
        index.show("added a page");
        index.refresh();
        index.show("refresh");
        index.add("blue teapot");
        index.add("blue cup");
        index.refresh();
        index.show("two more and a refresh");
        index.delete(0);
        index.add("green teapot");                              // a change is a delete and an add
        index.refresh();
        index.show("page 0 became page 3");
        index.merge();
        index.show("merge");
    }
}
