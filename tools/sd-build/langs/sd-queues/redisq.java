//@note The client is Jedis. It has one method for each command, with the name of the command in small letters. The options of a command are an object, such as XAutoClaimParams.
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
    //@ After 300 ms without a sign of life others may take the message. In a real system this would be many seconds.
    static final int VISIBILITY = 300;               // milliseconds a worker may be silent before others may take its message
    static final int MAX_TRIES = 3;
    static final RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));

    /** First a message whose worker went silent, else a new one. */
    static StreamEntry receive(String worker) {
        //@ XAUTOCLAIM: give me a message whose worker has been silent for too long.
        var old = r.xautoclaim(QUEUE, TEAM, worker, VISIBILITY, new StreamEntryID(), new XAutoClaimParams().count(1)).getValue();
        if (!old.isEmpty()) return old.getFirst();
        //@ XREADGROUP with this entry, which is written as >, means: only messages that nobody in the team has received yet.
        var onlyNew = Map.of(QUEUE, StreamEntryID.XREADGROUP_UNDELIVERED_ENTRY);
        var fresh = r.xreadGroup(TEAM, worker, new XReadGroupParams().count(1), onlyNew);
        return fresh == null || fresh.isEmpty() ? null : fresh.getFirst().getValue().getFirst();
    }

    static boolean work(String worker) {
        StreamEntry message = receive(worker);
        if (message == null) return false;
        StreamEntryID id = message.getID();
        String text = message.getFields().get("text");
        //@ Redis counts how often each message was delivered.
        long tries = r.xpending(QUEUE, TEAM, new XPendingParams(id, id, 1)).getFirst().getDeliveredTimes();
        if (tries > MAX_TRIES) {
            //@ Too many tries: put it aside and ack it, so that it leaves the stream of the team.
            r.xadd(DEAD, StreamEntryID.NEW_ENTRY, Map.of("text", text, "tries", String.valueOf(tries - 1)));
            r.xack(QUEUE, TEAM, id);
            System.out.println(worker + ": '" + text + "' failed " + (tries - 1) + " times, moved to the dead letter queue");
        } else if (text.contains("{{")) {
            //@ A failure needs no command. No ack is enough, and the time brings it back.
            System.out.println(worker + ": '" + text + "' try " + tries + " fails, no ack");
        } else {
            r.xack(QUEUE, TEAM, id);
            //@ The line above, XACK, removed the message from the pending list.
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
        //@ Create the stream and the team that reads from it.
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
