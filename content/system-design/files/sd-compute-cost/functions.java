// 7.7 Compute, autoscaling and cost
// Program "functions" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java functions.java (Java 21 or newer).

// A tiny function platform: it starts a process when no free one is there, keeps it warm, and uses it again.
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.Writer;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.ConcurrentLinkedDeque;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    /** One environment. This part runs in a process of its own. */
    static void worker() throws IOException, InterruptedException {
        Thread.sleep(400);                            // load libraries, open connections: the start that somebody must wait for
        System.out.println("ready");
        var requests = new BufferedReader(new InputStreamReader(System.in));
        while (requests.readLine() != null) {
            Thread.sleep(100);
            System.out.println("done");
        }
    }

    record Environment(Process process, Writer requests, BufferedReader answers) {}

    static class Platform {
        final ConcurrentLinkedDeque<Environment> free = new ConcurrentLinkedDeque<>();
        final AtomicInteger started = new AtomicInteger();

        Platform(int prepared) throws IOException {
            for (int i = 0; i < prepared; i++) free.push(start());
        }

        Environment start() throws IOException {
            started.incrementAndGet();
            String java = ProcessHandle.current().info().command().orElse("java");
            var process = new ProcessBuilder(java, "-cp", System.getProperty("java.class.path"), "Main", "worker").start();
            var environment = new Environment(process, process.outputWriter(), process.inputReader());
            environment.answers().readLine();         // wait until it says ready
            return environment;
        }

        /** Answers one request and says whether it met a cold start. */
        boolean call() throws IOException {
            var environment = free.poll();            // one request in one process at a time
            boolean cold = environment == null;
            if (cold) environment = start();
            environment.requests().write("go\n");
            environment.requests().flush();
            environment.answers().readLine();
            free.push(environment);
            return cold;
        }

        void close() throws IOException, InterruptedException {
            for (var environment : free) {
                environment.requests().close();
                environment.process().waitFor();
            }
        }
    }

    record Result(boolean cold, double seconds) {}

    static List<Result> crowd(Platform platform, int n) throws Exception {
        Callable<Result> visitor = () -> {
            long start = System.nanoTime();
            boolean cold = platform.call();
            return new Result(cold, (System.nanoTime() - start) / 1e9);
        };
        var results = new ArrayList<Result>();
        try (var visitors = Executors.newVirtualThreadPerTaskExecutor()) {
            for (var answer : visitors.invokeAll(Collections.nCopies(n, visitor))) results.add(answer.get());
        }
        return results;
    }

    public static void main(String[] args) throws Exception {
        if (args.length > 0) {
            worker();
            return;
        }
        var crowds = new LinkedHashMap<String, Integer>();
        crowds.put("a first visitor", 1);
        crowds.put("the next one", 1);
        crowds.put("a crowd of 4", 4);
        crowds.put("the same crowd again", 4);
        crowds.put("a crowd of 6", 6);
        for (int prepared : new int[] {0, 4}) {
            var platform = new Platform(prepared);
            System.out.println(prepared + " processes were started beforehand");
            for (var entry : crowds.entrySet()) {
                var results = crowd(platform, entry.getValue());
                long cold = results.stream().filter(Result::cold).count();
                double slowest = results.stream().mapToDouble(Result::seconds).max().orElseThrow();
                System.out.printf("   %-21s cold starts: %d, slowest answer %s 0.4 s%n",
                        entry.getKey(), cold, slowest > 0.4 ? "above" : "below");
            }
            System.out.println("   processes started in all: " + platform.started);
            platform.close();
        }
    }
}
