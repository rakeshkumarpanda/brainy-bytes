// 2.6 Rate limiting and load shedding
// Program "race" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" race.java (Java 21 or newer).

// 20 requests of one customer arrive on many app servers in the same moment. The limit is 10.
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.BrokenBarrierException;
import java.util.concurrent.Callable;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    static final int LIMIT = 10, CROWD = 20;
    static final CyclicBarrier together = new CyclicBarrier(CROWD);
    static RedisClient r;

    static boolean lookThenWrite(String key) throws InterruptedException, BrokenBarrierException {
        String text = r.get(key);
        int count = text == null ? 0 : Integer.parseInt(text);
        together.await();                       // the unlucky moment: everybody has looked, nobody has written
        if (count >= LIMIT) return false;
        r.set(key, String.valueOf(count + 1), SetParams.setParams().ex(60));
        return true;
    }

    static boolean oneStep(String key) throws InterruptedException, BrokenBarrierException {
        long count = r.incr(key);               // Redis adds and answers in one step
        together.await();
        if (count == 1) r.expire(key, 60);
        return count <= LIMIT;
    }

    static void crowd(String name, Callable<Boolean> rule) throws InterruptedException, ExecutionException {
        int allowed = 0;
        try (var team = Executors.newFixedThreadPool(CROWD)) {
            List<Future<Boolean>> answers = new ArrayList<>();
            for (int i = 0; i < CROWD; i++) answers.add(team.submit(rule));
            for (var answer : answers) {
                if (answer.get()) allowed++;
            }
        }
        System.out.printf("%-16s allowed %2d of %d, the counter in Redis says %s%n", name, allowed, CROWD, r.get(name));
    }

    public static void main(String[] args) throws InterruptedException, ExecutionException {
        r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
        crowd("look then write", () -> lookThenWrite("look then write"));
        crowd("one step", () -> oneStep("one step"));
        r.close();
    }
}
