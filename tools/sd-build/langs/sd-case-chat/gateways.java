//@note Jedis blocks the thread that listens on a channel, so each gateway is a thread of its own. A CountDownLatch waits until its subscription stands.
// Finding the phones of a group on a real Redis: a table of sessions, one call for each gateway, and a gateway that dies.
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.TreeMap;
import java.util.concurrent.CountDownLatch;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import redis.clients.jedis.JedisPubSub;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    static final RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));

    record Member(String user, String gate, boolean offline) {}

    static final List<Member> members = IntStream.rangeClosed(1, 200)                   // 200 members on 4 gateways
            .mapToObj(i -> new Member("u" + i, "g" + (i % 4 + 1), i % 5 == 0)).toList();
    static final List<String> log = new ArrayList<>();                                  // the log of the chat, stored once

    static class Gateway extends JedisPubSub {
        final CountDownLatch listening = new CountDownLatch(1);
        final Thread thread;

        Gateway(String gate) throws InterruptedException {
            thread = Thread.ofPlatform().daemon().start(() -> r.subscribe(this, gate));
            listening.await();
        }

        @Override public void onSubscribe(String channel, int count) {
            listening.countDown();
        }

        void die() throws InterruptedException {
            unsubscribe();
            thread.join();
        }
    }

    static void connect(String user, String gate) {
        //@ A session ends after 400 ms unless it is renewed. In real life it would be about a minute.
        r.set("where:" + user, gate, SetParams.setParams().px(400));                    // a session is a promise with an end
    }

    static void send(String text) {
        log.add(text);
        //@ The sessions of all members are fetched in one question.
        List<String> where = r.mget(members.stream().map(m -> "where:" + m.user()).toArray(String[]::new));     // one question for all members
        Map<String, Long> byGate = where.stream().filter(Objects::nonNull)
                .collect(Collectors.groupingBy(gate -> gate, TreeMap::new, Collectors.counting()));
        long reached = 0;
        for (var entry : byGate.entrySet()) {
            String gate = entry.getKey();
            long users = entry.getValue();
            //@ The answer is the number of listeners. Zero means that the gateway is gone.
            if (r.publish(gate, log.size() + "|" + text + "|" + users) > 0) {           // how many gateways listened: 1 or 0
                reached += users;
            } else {
                System.out.println("    nobody listens on " + gate + ": " + users + " phones wait for their next connection");
            }
        }
        long asleep = where.stream().filter(Objects::isNull).count();
        System.out.printf("  no. %d: 1 write, %d calls, %d phones reached, %d get a push%n", log.size(), byGate.size(), reached, asleep);
    }

    public static void main(String[] args) throws InterruptedException {
        Map<String, Gateway> lines = new TreeMap<>();
        for (String gate : List.of("g1", "g2", "g3", "g4")) lines.put(gate, new Gateway(gate));
        for (Member m : members) {
            if (!m.offline()) connect(m.user(), m.gate());
        }

        System.out.println("all four gateways are up");
        send("Dinner at eight?");
        System.out.println("gateway 2 dies, and its sessions are still in the table");
        //@ Gateway 2 dies. Its sessions stay in the table for a moment.
        lines.get("g2").die();
        Thread.sleep(50);
        send("Or at nine?");
        System.out.println("a moment later the old sessions have ended, and the living gateways have renewed theirs");
        Thread.sleep(450);
        for (Member m : members) {
            if (!m.offline() && !m.gate().equals("g2")) connect(m.user(), m.gate());
        }
        send("Fine, nine.");
        System.out.println("the phones of gateway 2 connect to gateway 3 and ask for everything after no. 1");
        List<Member> back = members.stream().filter(m -> m.gate().equals("g2") && !m.offline()).toList();
        //@ The phones come back on another gateway, with the last number that they have.
        for (Member m : back) connect(m.user(), "g3");
        System.out.println("  " + back.size() + " phones get " + log.subList(1, log.size()));
        send("See you!");
    }
}
