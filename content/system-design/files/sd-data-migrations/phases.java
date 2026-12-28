// 7.4 Changing data while the system runs
// Program "phases" in Java, from the Brainy Bytes System Design subject.
// Run it with java phases.java (Java 21 or newer).

// Four versions of a program share one table. Which of them may run side by side, and how far back can we go?
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

public class Main {
    record Version(String name, String reads, List<String> writes) {
        String shortName() {
            return name.substring(0, 2);
        }

        /** A row is written by one version and read by this one: is the value there? */
        boolean misses(Version writer) {
            Map<String, String> row = writer.writes.stream().collect(Collectors.toMap(column -> column, column -> "Asha"));
            return !row.containsKey(reads);
        }
    }

    public static void main(String[] args) {
        var versions = List.of(
                new Version("v1 knows only name     ", "name", List.of("name")),
                new Version("v2 writes both         ", "name", List.of("name", "full")),
                new Version("v3 reads the new one   ", "full", List.of("name", "full")),
                new Version("v4 forgets the old one ", "full", List.of("full")));

        System.out.println("may both run at the same time?");
        for (int[] pair : new int[][] {{0, 1}, {1, 2}, {2, 3}, {0, 2}, {0, 3}, {1, 3}}) {
            Version a = versions.get(pair[0]), b = versions.get(pair[1]);
            boolean bad = b.misses(a) || a.misses(b);
            System.out.println("  " + a.shortName() + " with " + b.shortName() + ": "
                    + (bad ? "no, a value would be missing" : "yes"));
        }

        System.out.println("the version on the left has written rows. Who can still read them?");
        for (var writer : versions) {
            System.out.println("  " + writer.name() + " " + versions.stream()
                    .map(reader -> reader.shortName() + (reader.misses(writer) ? " no " : " yes"))
                    .collect(Collectors.joining(" ")));
        }
    }
}
