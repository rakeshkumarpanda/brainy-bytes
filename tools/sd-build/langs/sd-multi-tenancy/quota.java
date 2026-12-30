//@note The library loads each script once with scriptLoad and then calls it by its fingerprint. The answer of a script is a list of objects, and here it holds a number and a text.
// Two limits for each customer: requests in a second, and expensive jobs at the same time. The plan decides the numbers.
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import redis.clients.jedis.RedisClient;

public class Main {
    record Plan(int rate, int burst, int jobs) {}

    static final RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
    //@ The burst lets somebody be quick for a moment, as when a page loads ten things.
    static final Map<String, Plan> PLANS = Map.of("free", new Plan(2, 4, 1), "team", new Plan(20, 40, 3));
    static final Map<String, String> tenants = Map.of("small", "free", "whale", "team");

    static final String BUCKET = r.scriptLoad("""
            local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
            local rate, burst, now = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
            local tokens = math.min(burst, (tonumber(b[1]) or burst) + (now - (tonumber(b[2]) or now)) * rate)
            local ok = tokens >= 1
            if ok then tokens = tokens - 1 end
            redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'at', tostring(now))
            redis.call('EXPIRE', KEYS[1], math.ceil(burst / rate) + 1)
            if ok then return {1, '0'} end
            return {0, tostring((1 - tokens) / rate)}
            """);

    static final String SLOT = r.scriptLoad("""
            //@ Each running job has an end written beside it. If the worker dies, its place becomes free after that.
            redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])         -- slots of workers that died
            //@ Count and take a place in one step, so that two servers cannot take the last place together.
            if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
            redis.call('ZADD', KEYS[1], ARGV[3], ARGV[4])
            return 1
            """);

    static Plan planOf(String tenant) { return PLANS.get(tenants.get(tenant)); }

    static String request(String tenant, int now) {
        Plan p = planOf(tenant);
        var answer = (List<?>) r.evalsha(BUCKET, List.of("rate:" + tenant), List.of("" + p.rate(), "" + p.burst(), "" + now));
        if (answer.get(0).equals(1L)) return "200";
        //@ Tell the client how long to wait, in the header Retry-After.
        return "429 try again in %.1f s".formatted(Double.parseDouble((String) answer.get(1)));
    }

    static String begin(String tenant, String job, int now) {
        int lease = 300;
        var ok = r.evalsha(SLOT, List.of("jobs:" + tenant), List.of("" + now, "" + planOf(tenant).jobs(), "" + (now + lease), job));
        return ok.equals(1L) ? "started" : "waits";
    }

    static List<String> requests(String tenant, int now, int count) {
        List<String> answers = new ArrayList<>();
        for (int i = 0; i < count; i++) answers.add(request(tenant, now));
        return answers;
    }

    public static void main(String[] args) {
        List<String> answers = requests("whale", 100, 60);
        System.out.println("whale sends 60 requests at once: " + Collections.frequency(answers, "200") + " served, the next answer: " + answers.getLast());
        System.out.println("small, in the same moment:       " + requests("small", 100, 5));
        System.out.println("small, one second later:         " + requests("small", 101, 3));

        List<String> exports = new ArrayList<>();
        for (int i = 0; i < 4; i++) exports.add(begin("whale", "export-" + i, 100));
        System.out.println("whale starts four exports:       " + exports);
        System.out.println("small starts one:                " + begin("small", "export-1", 100));
        r.zrem("jobs:whale", "export-0");
        System.out.println("one of the whale is finished:    " + begin("whale", "export-3", 160));
        System.out.println("a worker died without a word:    " + begin("small", "export-2", 200) + " | after its lease: " + begin("small", "export-2", 401));
        r.close();
    }
}
