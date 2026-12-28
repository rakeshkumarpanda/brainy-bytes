//@note The requests are 20 threads that share one Jedis client with a pool of connections. A CyclicBarrier lets them meet at one point.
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

    //@ Three steps with gaps between them.
    static boolean lookThenWrite(String key) throws InterruptedException, BrokenBarrierException {
        String text = r.get(key);
        int count = text == null ? 0 : Integer.parseInt(text);
        //@ The barrier waits until all 20 threads have looked.
        together.await();                       // the unlucky moment: everybody has looked, nobody has written
        if (count >= LIMIT) return false;
        //@ Everybody writes the same number, 1.
        r.set(key, String.valueOf(count + 1), SetParams.setParams().ex(60));
        return true;
    }

    static boolean oneStep(String key) throws InterruptedException, BrokenBarrierException {
        //@ One step inside Redis. Each thread gets its own number.
        long count = r.incr(key);               // Redis adds and answers in one step
        together.await();
        //@ The first one of the minute gives the counter an end.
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
