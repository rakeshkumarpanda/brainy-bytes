// 2.5 Queues and async work
// Program "redisq" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" redisq.java (Java 21 or newer).

// A queue on a real Redis stream: receive, acknowledge, a crashed worker, and a message that never works.
import java.util.List;
import java.util.Map;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.StreamEntryID;
import redis.clients.jedis.params.XAutoClaimParams;
import redis.clients.jedis.params.XPendingParams;
import redis.clients.jedis.params.XReadGroupParams;
import redis.clients.jedis.resps.StreamEntry;

public class Main {
    static final String QUEUE = "mail", TEAM = "senders", DEAD = "mail:dead";
    static final int VISIBILITY = 300;               // milliseconds a worker may be silent before others may take its message
    static final int MAX_TRIES = 3;
    static final RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));

    /** First a message whose worker went silent, else a new one. */
    static StreamEntry receive(String worker) {
        var old = r.xautoclaim(QUEUE, TEAM, worker, VISIBILITY, new StreamEntryID(), new XAutoClaimParams().count(1)).getValue();
        if (!old.isEmpty()) return old.getFirst();
        var onlyNew = Map.of(QUEUE, StreamEntryID.XREADGROUP_UNDELIVERED_ENTRY);
        var fresh = r.xreadGroup(TEAM, worker, new XReadGroupParams().count(1), onlyNew);
        return fresh == null || fresh.isEmpty() ? null : fresh.getFirst().getValue().getFirst();
    }

    static boolean work(String worker) {
        StreamEntry message = receive(worker);
        if (message == null) return false;
        StreamEntryID id = message.getID();
        String text = message.getFields().get("text");
        long tries = r.xpending(QUEUE, TEAM, new XPendingParams(id, id, 1)).getFirst().getDeliveredTimes();
        if (tries > MAX_TRIES) {
            r.xadd(DEAD, StreamEntryID.NEW_ENTRY, Map.of("text", text, "tries", String.valueOf(tries - 1)));
            r.xack(QUEUE, TEAM, id);
            System.out.println(worker + ": '" + text + "' failed " + (tries - 1) + " times, moved to the dead letter queue");
        } else if (text.contains("{{")) {
            System.out.println(worker + ": '" + text + "' try " + tries + " fails, no ack");
        } else {
            r.xack(QUEUE, TEAM, id);
            System.out.println(worker + ": '" + text + "' sent on try " + tries + ", ack");
        }
        return true;
    }

    static void workUntilEmpty(String worker) {
        boolean more = true;
        while (more) more = work(worker);
    }

    static long pending() {
        return r.xpending(QUEUE, TEAM).getTotal();
    }

    public static void main(String[] args) throws InterruptedException {
        r.xgroupCreate(QUEUE, TEAM, new StreamEntryID(), true);
        for (String text : List.of("welcome asha", "welcome ben", "BROKEN {{name}}", "welcome chen")) {
            r.xadd(QUEUE, StreamEntryID.NEW_ENTRY, Map.of("text", text));
        }

        System.out.println("ana: takes '" + receive("ana").getFields().get("text") + "' and crashes before the ack");
        System.out.println("messages without an ack: " + pending());
        workUntilEmpty("bo");
        System.out.println("bo: nothing to do");
        while (pending() > 0) {
            Thread.sleep(VISIBILITY + 50);           // silent messages become visible again
            workUntilEmpty("bo");
        }
        System.out.println("without an ack: " + pending() + "   in the dead letter queue: " + r.xlen(DEAD));
        r.close();
    }
}
