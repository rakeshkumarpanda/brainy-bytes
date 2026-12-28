//@note Jedis gives the number of a stream entry as a StreamEntryID, which has the two parts of the number ready. The script runs inside Redis, so it is the same text in every language.
// Numbers and a short memory: a client that was away for a moment gets exactly what it missed.
import java.util.List;
import redis.clients.jedis.RedisClient;

public class Main {
    record Event(long number, String text) {
        public String toString() {
            return "(" + number + ", '" + text + "')";
        }
    }

    record Answer(String verdict, List<Event> missed) {
        public String toString() {
            return verdict + " " + missed;
        }
    }

    //@ The drawer holds five events. Real systems choose some minutes.
    static final int KEEP = 5;                              // the memory for each user: the last 5 events
    //@ INCR gives the next number of this user, and XADD stores the event under it.
    static final String ADD = """
            local n = redis.call('INCR', KEYS[1])                          -- the next number of this user
            redis.call('XADD', KEYS[2], 'MAXLEN', ARGV[2], n .. '-0', 'text', ARGV[1])
            return n
            """;
    static final RedisClient redis = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));

    static void push(String user, String text) {
        redis.eval(ADD, List.of("seq:" + user, "events:" + user), List.of(text, String.valueOf(KEEP)));
    }

    static List<Event> events(String user, String from) {
        return redis.xrange("events:" + user, from, "+").stream()
                .map(entry -> new Event(entry.getID().getTime(), entry.getFields().get("text"))).toList();
    }

    static Answer resume(String user, long last) {
        String counter = redis.get("seq:" + user);
        long newest = counter == null ? 0 : Long.parseLong(counter);
        //@ The client knows more than we do. That happens when the server has lost its data and began to count again.
        if (last > newest) return new Answer("unknown number, load everything", List.of());
        var oldest = redis.xrange("events:" + user, "-", "+", 1);
        //@ The first one she needs is older than the oldest we have.
        if (last < newest && oldest.getFirst().getID().getTime() > last + 1) return new Answer("too long away, load everything", List.of());
        //@ The round bracket means: greater than this number, without it.
        return new Answer("resumed", events(user, "(" + last + "-0"));      // everything after the last number
    }

    public static void main(String[] args) {
        for (String text : List.of("hello", "are you there", "see you at 8")) push("asha", text);
        System.out.println("Asha has seen up to number 3, then her line breaks");
        for (String text : List.of("bring tea", "and cups")) push("asha", text);
        System.out.println("back after a short tunnel: " + resume("asha", 3));
        System.out.println("nothing was missed:        " + resume("asha", 5));
        for (int i = 6; i < 13; i++) push("asha", "message " + i);
        System.out.println("back after a long flight:  " + resume("asha", 5));
        System.out.println("events in memory: " + events("asha", "-").stream().map(Event::number).toList());
        System.out.println("a number from nowhere:     " + resume("asha", 99));
        redis.close();
    }
}
