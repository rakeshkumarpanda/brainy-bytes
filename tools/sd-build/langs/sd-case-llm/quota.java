//@note The twenty requests are normal threads, and the client from RedisClient.create has a pool of connections that they share. The twenty lengths of the answers are written out. They are the ones that the Python program drew, so the numbers are the same.
// One team may use 30,000 tokens in this minute. Twenty requests arrive at the same moment.
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.CyclicBarrier;
import java.util.function.IntConsumer;
import java.util.stream.IntStream;
import redis.clients.jedis.RedisClient;

public class Main {
    static final int LIMIT = 30_000, PROMPT = 2_000, MAX = 1_000;     // a prompt has 2,000 tokens, an answer has 1,000 at most
    // what the model will really write, nobody knows it yet
    static final int[] ANSWERS = {170, 205, 102, 419, 252, 295, 129, 96, 84, 60, 255, 331, 198, 441, 80, 163, 316, 324, 234, 191};
    static final List<String> KEYS = List.of("left:team-tea", "open:team-tea");
    static RedisClient r;

    static final String RESERVE = """
            //@ Look and lend in one step. Nobody can come between.
            local left = tonumber(redis.call('GET', KEYS[1]))
            local need = tonumber(ARGV[2])
            if left < need then return 0 end
            redis.call('DECRBY', KEYS[1], need)
            //@ The open loan has the name of the request.
            redis.call('HSET', KEYS[2], ARGV[1], need)                      -- an open loan, with the name of the request
            return 1""";
    static final String SETTLE = """
            local lent = redis.call('HGET', KEYS[2], ARGV[1])
            //@ A second settlement finds no loan and changes nothing.
            if not lent then return 0 end                                   -- settled before, so do nothing
            redis.call('HDEL', KEYS[2], ARGV[1])
            //@ What was lent and not used goes back.
            redis.call('INCRBY', KEYS[1], tonumber(lent) - tonumber(ARGV[2]))
            return 1""";

    static boolean script(String text, int request, int tokens) {
        return r.eval(text, KEYS, List.of("" + request, "" + tokens)).equals(1L);
    }

    static void meet(CyclicBarrier gate) {
        try {
            gate.await();
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    static void together(IntConsumer work) throws InterruptedException {    // all twenty at the same moment
        var ready = new CyclicBarrier(20);
        var crew = IntStream.range(0, 20).mapToObj(n -> new Thread(() -> {
            meet(ready);
            work.accept(n);
        })).toList();
        crew.forEach(Thread::start);
        for (Thread t : crew) t.join();
    }

    public static void main(String[] args) throws InterruptedException {
        r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));

        r.set("used", "0");
        var gate = new CyclicBarrier(20);
        together(n -> {                                               // look first, count when the answer is complete
            //@ The careless way: look now, count later.
            boolean allowed = Integer.parseInt(r.get("used")) < LIMIT;
            meet(gate);                                               // all of them have looked, now the model works
            if (allowed) r.incrBy("used", PROMPT + ANSWERS[n]);
        });
        System.out.printf("look first, count later:   %,d tokens used of %,d%n", Integer.parseInt(r.get("used")), LIMIT);

        r.set(KEYS.get(0), "" + LIMIT);
        List<Integer> passed = Collections.synchronizedList(new ArrayList<>());
        together(n -> {
            if (script(RESERVE, n, PROMPT + MAX)) passed.add(n);
        });
        System.out.println("reserve the largest case:  " + passed.size() + " requests pass, " + (20 - passed.size())
                + " are told to wait, left: " + r.get(KEYS.get(0)));

        int used = 0;
        for (int i = 0; i < passed.size(); i++) {                     // the first one that passed gets the first answer
            int cost = PROMPT + ANSWERS[i];
            //@ Every answer is ready and is settled.
            script(SETTLE, passed.get(i), cost);
            used += cost;
        }
        script(SETTLE, passed.get(0), PROMPT + ANSWERS[0]);           // the message comes a second time
        int left = Integer.parseInt(r.get(KEYS.get(0)));
        System.out.printf("after settling:            used %,d, left %,d, together %,d%n", used, left, used + left);

        int more = 0;
        for (int n = 0; n < 20; n++) {
            //@ The ten that were refused try again.
            if (!passed.contains(n) && script(RESERVE, n, PROMPT + MAX)) more++;
        }
        System.out.println("now also pass:             " + more + " more, open loans: " + r.hlen(KEYS.get(1)));
        r.close();
    }
}
