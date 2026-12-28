//@note The forty workers are threads that share one Jedis client. Its pool gets forty connections, because the usual pool has only eight. The buyers stand in a queue that many threads may use at once.
// A flash sale: 5,000 people, 100 phones, one real Redis. First the careless way, then one script that cannot be interrupted.
import java.net.URI;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.function.UnaryOperator;
import java.util.stream.IntStream;
import redis.clients.jedis.ConnectionPoolConfig;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.StreamEntryID;
import redis.clients.jedis.params.XAddParams;

public class Main {
    static final int WORKERS = 40;
    static RedisClient r;
    static String take;

    static final String TAKE = """
            //@ One phone for each person, also when somebody presses twice.
            if redis.call('SISMEMBER', KEYS[2], ARGV[1]) == 1 then return 'already' end
            //@ Look at the stock.
            if tonumber(redis.call('GET', KEYS[1])) < 1 then return 'sold out' end
            //@ Lower it. Nobody can have come between these two lines.
            redis.call('DECR', KEYS[1])
            redis.call('SADD', KEYS[2], ARGV[1])
            //@ The order is safe in the stream before the buyer hears yes.
            redis.call('XADD', KEYS[3], '*', 'buyer', ARGV[1])
            return 'yes'
            """;

    static String careless(String buyer) {
        //@ The careless way: two commands, and a gap between them.
        if (Integer.parseInt(r.get("stock")) > 0) {            // others look at the same moment
            r.decr("stock");
            r.xadd("orders", XAddParams.xAddParams(), Map.of("buyer", buyer));
            return "yes";
        }
        return "sold out";
    }

    static String script(String buyer) {
        return (String) r.evalsha(take, List.of("stock", "buyers", "orders"), List.of(buyer));
    }

    static List<String> sale(UnaryOperator<String> way, Collection<String> buyers) throws Exception {
        r.flushAll();
        r.set("stock", "100");
        var line = new ConcurrentLinkedQueue<>(buyers);
        List<String> answers = Collections.synchronizedList(new ArrayList<>());
        List<Future<?>> crowd = new ArrayList<>();
        try (var pool = Executors.newFixedThreadPool(WORKERS)) {
            for (int i = 0; i < WORKERS; i++) {
                crowd.add(pool.submit(() -> {
                    for (String buyer; (buyer = line.poll()) != null; ) answers.add(way.apply(buyer));
                }));
            }
            for (var worker : crowd) worker.get();
        }
        return answers;
    }

    public static void main(String[] args) throws Exception {
        var forty = new ConnectionPoolConfig();
        forty.setMaxTotal(WORKERS);
        String url = System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0");
        r = RedisClient.builder().fromURI(URI.create(url)).poolConfig(forty).build();
        take = r.scriptLoad(TAKE);

        List<String> people = new ArrayList<>(IntStream.range(0, 5000).mapToObj(n -> "p" + n).toList());
        sale(Main::careless, people);
        System.out.println("careless: more than 100 phones sold? " + (r.xlen("orders") > 100) + "   stock below zero? " + (Integer.parseInt(r.get("stock")) < 0));

        people.addAll(List.copyOf(people.subList(0, 300)));    // 300 people press twice
        var answers = sale(Main::script, people);
        System.out.println("script:   sold " + r.xlen("orders") + "   stock " + r.get("stock")
                + "   answers: yes " + Collections.frequency(answers, "yes") + ", sold out " + Collections.frequency(answers, "sold out")
                + "   different buyers " + r.scard("buyers"));
        System.out.println("asked again: " + script(r.srandmember("buyers")));

        var first = r.xrange("orders", (StreamEntryID) null, null, 1).getFirst();
        System.out.println("the first order waits in the stream: " + first.getFields().get("buyer").startsWith("p") + " and " + r.xlen("orders") + " orders are ready for the workers");
        r.close();
    }
}
