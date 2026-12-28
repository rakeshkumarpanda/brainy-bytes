//@note A record holds one song with its number, and a stream sorts the songs and takes the first three. LinkedHashMap keeps the order in which the songs came, so equal numbers would stay in this order.
// Three servers counted songs. Each one sends only its own best three. Who is number one of all?
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Entry(String song, int plays) {
        @Override
        public String toString() {
            return "(" + song + ", " + plays + ")";
        }
    }

    static List<Entry> top3(List<Entry> counts) {
        return counts.stream().sorted(Comparator.comparing(Entry::plays).reversed()).limit(3).toList();
    }

    /** Adds up the numbers of each song. */
    static List<Entry> addUp(List<List<Entry>> lists) {
        Map<String, Integer> total = new LinkedHashMap<>();
        for (List<Entry> list : lists) {
            for (Entry entry : list) total.merge(entry.song(), entry.plays(), Integer::sum);
        }
        List<Entry> sums = new ArrayList<>();
        total.forEach((song, plays) -> sums.add(new Entry(song, plays)));
        return sums;
    }

    static List<Entry> merge(List<List<Entry>> lists) {
        return top3(addUp(lists));
    }

    public static void main(String[] args) {
        List<List<Entry>> servers = List.of(
                List.of(new Entry("ant", 90), new Entry("bee", 85), new Entry("cat", 80), new Entry("owl", 79)),
                List.of(new Entry("dog", 95), new Entry("elk", 88), new Entry("fox", 84), new Entry("owl", 78)),
                List.of(new Entry("gnu", 92), new Entry("hen", 86), new Entry("jay", 81), new Entry("owl", 77)));

        System.out.println("each sends its best 3: " + merge(servers.stream().map(Main::top3).toList()));
        System.out.println("each sends everything: " + merge(servers));

        // now each song belongs to one server, chosen by its name
        List<List<Entry>> homes = List.of(new ArrayList<>(), new ArrayList<>(), new ArrayList<>());
        for (List<Entry> server : servers) {
            for (Entry entry : server) homes.get(entry.song().chars().sum() % 3).add(entry);
        }
        List<List<Entry>> best = homes.stream().map(home -> top3(addUp(List.of(home)))).toList();
        System.out.println("divided by song first: " + merge(best));
    }
}
