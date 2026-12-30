//@note Every question opens its own connection with the class Jedis, which gives up after 50 ms. An object of this class is closed by the try block, as with does it in Python.
// The lock on five independent Redis servers, step by step, and two bad days.
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import redis.clients.jedis.Jedis;
import redis.clients.jedis.exceptions.JedisException;
import redis.clients.jedis.params.SetParams;

public class Main {
    static final int BASE = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8500"));
    static final int[] PORTS = {BASE + 1, BASE + 2, BASE + 3, BASE + 4, BASE + 5};
    static final Map<Integer, Process> running = new HashMap<>();

    static Jedis connect(int port) {
        return new Jedis("127.0.0.1", port, 50);           // a server that needs longer than 50 ms counts as dead
    }

    static void start(int port) throws IOException, InterruptedException {
        running.put(port, new ProcessBuilder("redis-server", "--port", "" + port, "--save", "", "--loglevel", "warning")
                .redirectOutput(ProcessBuilder.Redirect.DISCARD).start());
        while (true) {
            try (Jedis r = connect(port)) {
                r.ping();
                return;
            } catch (JedisException e) {
                Thread.sleep(20);
            }
        }
    }

    static void stop(int port) throws InterruptedException {
        running.remove(port).destroyForcibly().waitFor();
    }

    //@ The five steps from the documentation, one server after the other to keep it readable.
    /** Steps 1 to 5: note the time, ask all, count, subtract the time that is gone, give back on failure. */
    static boolean lock(String name, long ttl, List<Integer> unreachable) {
        String secret = name + "-" + UUID.randomUUID();
        long begin = System.nanoTime();
        List<Integer> got = new ArrayList<>();
        for (int n = 1; n <= 5; n++) {
            if (unreachable.contains(n)) continue;
            try (Jedis r = connect(PORTS[n - 1])) {
                if (r.set("room", secret, SetParams.setParams().nx().px(ttl)) != null) got.add(n);
            } catch (JedisException e) {
                // no answer counts as no
            }
        }
        //@ What is left of the life of the lock, minus one percent and 2 ms for the drift of the clocks.
        double left = ttl - (System.nanoTime() - begin) / 1e6 - (ttl * 0.01 + 2);
        if (got.size() >= 3 && left > 0) {
            System.out.println("   " + name + " holds the lock with servers " + got);
            return true;
        }
        for (int port : PORTS) {
            try (Jedis r = connect(port)) {
                //@ Give back only what is ours. In production this check and the delete must be one step.
                if (secret.equals(r.get("room"))) r.del("room");
            } catch (JedisException e) {
                // this server is dead, there is nothing to give back
            }
        }
        System.out.println("   " + name + " gets only servers " + got + " and gives them back");
        return false;
    }

    static boolean lock(String name, long ttl) {
        return lock(name, ttl, List.of());
    }

    static void fresh() {
        for (int port : PORTS) {
            try (Jedis r = connect(port)) {
                r.flushAll();
            }
        }
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        try {
            for (int port : PORTS) start(port);
            System.out.println("a good day");
            lock("Asha", 10_000);
            lock("Bilal", 10_000);

            System.out.println("two servers are dead");
            fresh();
            stop(PORTS[3]);
            stop(PORTS[4]);
            lock("Asha", 10_000);
            start(PORTS[3]);
            start(PORTS[4]);

            System.out.println("Asha cannot reach 4 and 5, and server 3 restarts without a disk");
            fresh();
            lock("Asha", 10_000, List.of(4, 5));
            stop(PORTS[2]);
            start(PORTS[2]);
            lock("Bilal", 10_000);

            System.out.println("the same, but server 3 stays away until every old lock is over");
            fresh();
            //@ A short life, so that we can wait for its end.
            lock("Asha", 1_000, List.of(4, 5));
            stop(PORTS[2]);
            lock("Bilal", 1_000);
            Thread.sleep(1000);
            start(PORTS[2]);
            lock("Bilal", 1_000);
        } finally {
            running.values().forEach(Process::destroyForcibly);
        }
    }
}
