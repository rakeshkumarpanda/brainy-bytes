//@note An ArrayBlockingQueue with three places is the outbox of a line. Its method offer gives false at once when the queue is full, and never waits. The threads that listen and deliver are virtual threads, so a sleeping line costs almost nothing.
// Two gateways, four people, one Redis between them. A message must find people who are connected somewhere else.
import com.google.gson.Gson;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.CopyOnWriteArrayList;
import redis.clients.jedis.JedisPubSub;
import redis.clients.jedis.RedisClient;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0");
    static final Gson JSON = new Gson();

    record Message(String from, String text) {}

    /** Stands for one open WebSocket. inbox is what the gateway still has to send on this line. */
    static class Person {
        final String name, room;
        final boolean slow;
        //@ The limit for each line. Without it, one slow phone could fill the memory of the whole gateway.
        final BlockingQueue<String> inbox = new ArrayBlockingQueue<>(3);
        final List<String> got = new CopyOnWriteArrayList<>();
        volatile boolean open = true;

        Person(String name, String room, boolean slow) {
            this.name = name;
            this.room = room;
            this.slow = slow;
        }

        void deliver() {
            try {
                while (true) {
                    got.add(JSON.fromJson(inbox.take(), Message.class).text());
                    Thread.sleep(slow ? 60_000 : 0);
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
    }

    static class Gateway extends JedisPubSub {
        final Map<String, List<Person>> rooms = new HashMap<>();
        final RedisClient redis = RedisClient.create(URL);
        volatile int heard = 0;

        void join(Person person) {
            rooms.computeIfAbsent("room:" + person.room, room -> new CopyOnWriteArrayList<>()).add(person);
            Thread.startVirtualThread(person::deliver);
        }

        void listen() {
            //@ Only once for each room, not for each person.
            Thread.startVirtualThread(() -> redis.subscribe(this, rooms.keySet().toArray(String[]::new)));
        }

        long say(Person who, String text) {                         // any gateway can accept a message
            //@ Redis answers with the number of gateways that got a copy.
            return redis.publish("room:" + who.room, JSON.toJson(new Message(who.name, text)));
        }

        @Override
        public void onMessage(String room, String data) {           // Jedis calls this for every message
            heard++;
            for (Person person : rooms.get(room)) {
                //@ The decision about slow clients: close the line. The client will come back and ask for what it missed.
                if (!person.inbox.offer(data)) person.open = false; // this line cannot keep up
            }
        }
    }

    public static void main(String[] args) throws InterruptedException {
        var one = new Gateway();
        var two = new Gateway();
        var asha = new Person("Asha", "tea", false);
        var ben = new Person("Ben", "tea", false);
        var carl = new Person("Carl", "tea", true);
        var dev = new Person("Dev", "chess", false);
        one.join(asha);
        two.join(ben);
        two.join(carl);
        one.join(dev);
        one.listen();
        two.listen();
        Thread.sleep(500);
        System.out.println("Asha says hello in room tea, gateways that listen there: " + one.say(asha, "hello"));
        System.out.println("Dev says check in room chess, gateways that listen there: " + one.say(dev, "check"));
        Thread.sleep(200);
        System.out.println("gateway 1 heard " + one.heard + " messages, gateway 2 heard " + two.heard);
        for (int i = 1; i < 6; i++) {
            one.say(asha, "message " + i);
            Thread.sleep(20);
        }
        Thread.sleep(200);
        for (Person p : List.of(asha, ben, carl, dev)) {
            System.out.printf("%-5s %s got %s%n", p.name, p.open ? "open  " : "CLOSED", p.got);
        }
        for (Gateway gateway : List.of(one, two)) {
            gateway.unsubscribe();
            gateway.redis.close();
        }
    }
}
