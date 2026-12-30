// 6.5 Multi-tenancy: many customers on one system
// Program "fair" in Java, from the Brainy Bytes System Design subject.
// Run it with java fair.java (Java 21 or newer).

// One worker, one big customer and two small ones. Who waits how long?
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Deque;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Job(int second, String tenant) {}

    static Map<String, List<Integer>> run(List<Job> jobs, boolean fair) {
        List<Job> sorted = new ArrayList<>(jobs);
        sorted.sort(Comparator.comparing(Job::second));
        Deque<Job> todo = new ArrayDeque<>(sorted);
        Map<String, List<Integer>> waits = new LinkedHashMap<>();
        Map<String, Deque<Job>> lines = new LinkedHashMap<>();  // one waiting line for each tenant
        for (int now = 0; !todo.isEmpty() || !lines.isEmpty(); now++) {         // each job takes one second
            while (!todo.isEmpty() && todo.peek().second() <= now) {
                Job job = todo.poll();
                lines.computeIfAbsent(fair ? job.tenant() : "all", name -> new ArrayDeque<>()).add(job);
            }
            if (lines.isEmpty()) continue;
            String name = lines.keySet().iterator().next();     // the tenant whose turn it is
            Deque<Job> line = lines.remove(name);
            Job job = line.poll();
            waits.computeIfAbsent(job.tenant(), tenant -> new ArrayList<>()).add(now - job.second());
            if (!line.isEmpty()) lines.put(name, line);         // back to the end of the round
        }
        return waits;
    }

    public static void main(String[] args) {
        List<Job> jobs = new ArrayList<>();
        for (int i = 0; i < 12; i++) jobs.add(new Job(0, "whale"));
        jobs.addAll(List.of(new Job(1, "asha"), new Job(1, "ben"), new Job(2, "asha")));
        for (boolean fair : new boolean[] {false, true}) {
            System.out.println(fair ? "one line for each" : "one line for all");
            run(jobs, fair).forEach((tenant, w) -> {
                double average = w.stream().mapToInt(Integer::intValue).average().orElse(0);
                System.out.printf("   %-5s waits %s, on average %.1f s%n", tenant, w, average);
            });
        }
    }
}
