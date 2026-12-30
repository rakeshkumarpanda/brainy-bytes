// 7.7 Compute, autoscaling and cost
// Program "blind" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java blind.java (Java 21 or newer).

// Four connections to the database, and more and more customers. What does the processor meter show?
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

public class Main {
    static final int CONNECTIONS = 4;
    static final double WORK = 0.1;                              // each question keeps the database connection for 0.1 s
    static final BlockingQueue<Connection> POOL = new ArrayBlockingQueue<>(CONNECTIONS);

    record Round(double share, double longest, int most) {}

    static double processorSeconds() {
        return ProcessHandle.current().info().totalCpuDuration().orElseThrow().toMillis() / 1000.0;
    }

    static Round round(int rate, int seconds) throws InterruptedException {
        var longest = new AtomicLong();
        var inside = new AtomicInteger();
        int most = 0;
        double cpu = processorSeconds();
        long start = System.nanoTime();
        try (var requests = Executors.newVirtualThreadPerTaskExecutor()) {      // waits for all requests at the end
            for (int i = 0; i < rate * seconds; i++) {
                Thread.sleep(Math.max(0, (start + i * 1_000_000_000L / rate - System.nanoTime()) / 1_000_000));
                most = Math.max(most, inside.incrementAndGet());
                requests.submit(() -> {
                    long arrived = System.nanoTime();
                    var c = POOL.take();                         // wait here until a connection is free
                    longest.accumulateAndGet(System.nanoTime() - arrived, Math::max);
                    try (var question = c.prepareStatement("SELECT pg_sleep(?)")) {
                        question.setDouble(1, WORK);
                        question.execute();                      // the database works, our own processor does nothing
                    } finally {
                        POOL.put(c);
                        inside.decrementAndGet();
                    }
                    return null;
                });
            }
        }
        double share = (processorSeconds() - cpu) / ((System.nanoTime() - start) / 1e9);
        return new Round(share, longest.get() / 1e9, most);
    }

    public static void main(String[] args) throws SQLException, InterruptedException {
        for (int i = 0; i < CONNECTIONS; i++) POOL.put(DriverManager.getConnection(System.getenv("SD_PG_JDBC")));
        System.out.printf("room for %.0f requests per second%n", CONNECTIONS / WORK);
        for (int rate : new int[] {20, 60}) {
            var r = round(rate, 3);
            System.out.printf("%d per second: processor %s, longest wait %s, most requests inside at once: %s%n", rate,
                    r.share() < 0.25 ? "below 25%" : "busy",
                    r.longest() < 0.1 ? "under 0.1 s" : "about %.0f s".formatted(r.longest()),
                    r.most() < 10 ? "under 10" : "about " + 10 * Math.round(r.most() / 10.0));
        }
        for (var c : POOL) c.close();
    }
}
