//@note The pool is an ArrayBlockingQueue with four connections. Each request is a virtual thread, and it costs almost nothing while it waits.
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
    //@ Four connections, and each request needs one of them for 0.1 seconds.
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
                //@ The requests arrive in even steps, whether the old ones are done or not.
                Thread.sleep(Math.max(0, (start + i * 1_000_000_000L / rate - System.nanoTime()) / 1_000_000));
                most = Math.max(most, inside.incrementAndGet());
                requests.submit(() -> {
                    long arrived = System.nanoTime();
                    //@ If all four are taken, the request stands here and costs no processor time.
                    var c = POOL.take();                         // wait here until a connection is free
                    longest.accumulateAndGet(System.nanoTime() - arrived, Math::max);
                    try (var question = c.prepareStatement("SELECT pg_sleep(?)")) {
                        question.setDouble(1, WORK);
                        //@ The database works or waits. Our program does nothing in the meantime.
                        question.execute();                      // the database works, our own processor does nothing
                    } finally {
                        POOL.put(c);
                        inside.decrementAndGet();
                    }
                    return null;
                });
            }
        }
        //@ Processor time divided by time on the clock.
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
