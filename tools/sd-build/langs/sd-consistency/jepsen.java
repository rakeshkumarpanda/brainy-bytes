//@note The proxy and the clients are virtual threads, one for each direction of a connection. An object of the class Jedis is one connection and belongs to one thread at a time, so every client opens its own.
// A tiny test in the style of Jepsen: real Redis servers, a slow line between them, and a check of the recorded history.
import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.stream.Collectors;
import redis.clients.jedis.Jedis;
import redis.clients.jedis.exceptions.JedisConnectionException;

public class Main {
    static final int BASE = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8500"));
    static final int FIRST = BASE + 1, SECOND = BASE + 2, LINE = BASE + 3;
    static volatile int delay = 0;                         // ms on the line between the two servers
    static volatile boolean cut = false;

    static Process start(int port, String... more) throws IOException, InterruptedException {
        List<String> command = new ArrayList<>(List.of("redis-server", "--port", "" + port, "--save", "", "--loglevel", "warning"));
        command.addAll(List.of(more));
        Process server = new ProcessBuilder(command).redirectOutput(ProcessBuilder.Redirect.DISCARD).start();
        while (true) {
            try (Jedis r = new Jedis("127.0.0.1", port)) {
                r.ping();
                return server;
            } catch (JedisConnectionException e) {
                Thread.sleep(20);                          // not up yet
            }
        }
    }

    //@ The network that we control. A delay, or a cut that keeps the bytes back.
    static void carry(Socket from, Socket to) {
        byte[] data = new byte[65536];
        try (from; to) {
            for (int n; (n = from.getInputStream().read(data)) > 0; ) {
                Thread.sleep(delay);
                while (cut) Thread.sleep(10);
                to.getOutputStream().write(data, 0, n);
            }
        } catch (IOException | InterruptedException e) {
            // the connection is gone, there is nothing left to carry
        }
    }

    static void proxy(ServerSocket door) {
        try {
            while (true) {
                Socket a = door.accept(), b = new Socket("127.0.0.1", FIRST);
                Thread.startVirtualThread(() -> carry(a, b));
                Thread.startVirtualThread(() -> carry(b, a));
            }
        } catch (IOException e) {
            // the door was closed at the end of the program
        }
    }

    record Op(String who, String kind, String value, long start, long end) {}

    //@ The search from the lesson on linearizability, a little shorter.
    static boolean linearizable(List<Op> todo, String value) {
        long firstEnd = todo.stream().mapToLong(Op::end).min().orElse(0);
        return todo.isEmpty() || todo.stream().anyMatch(op ->
                op.start() <= firstEnd && (op.kind().equals("write") || op.value().equals(value))
                && linearizable(todo.stream().filter(o -> o != op).toList(), op.value()));
    }

    /** One step of a client: wait, then write the value, or read if there is no value. */
    record Step(int pause, int port, String write) {}

    static void client(String who, List<Step> steps, long begin, ConcurrentLinkedQueue<Op> history) {
        try (Jedis first = new Jedis("127.0.0.1", FIRST); Jedis second = new Jedis("127.0.0.1", SECOND)) {
            for (Step step : steps) {
                Thread.sleep(step.pause());
                Jedis server = step.port() == FIRST ? first : second;
                //@ The bar of an operation: from here until the answer is there.
                long t = System.nanoTime();
                String value = step.write() == null ? server.get("x") : step.write();
                if (step.write() != null) server.set("x", value);
                history.add(new Op(who, step.write() == null ? "read" : "write", value,
                        (t - begin) / 1_000_000, (System.nanoTime() - begin) / 1_000_000));
            }
        } catch (InterruptedException e) {
            throw new IllegalStateException(e);
        }
    }

    static void test(String name, Jedis first, int readFirst, int readThen, int pause) throws InterruptedException {
        first.set("x", "0");
        //@ Both servers begin with the same value.
        first.waitReplicas(1, 3000);
        var history = new ConcurrentLinkedQueue<Op>();     // both clients write into it
        long begin = System.nanoTime();
        var writes = List.of(new Step(50, FIRST, "1"), new Step(300, FIRST, "2"));
        var reads = List.of(new Step(100, readFirst, null), new Step(pause, readThen, null), new Step(500, readThen, null));
        Thread writer = Thread.startVirtualThread(() -> client("writer", writes, begin, history));
        Thread reader = Thread.startVirtualThread(() -> client("reader", reads, begin, history));
        writer.join();
        reader.join();
        System.out.println(name + ": " + history.stream().sorted(Comparator.comparingLong(Op::start))
                .map(op -> op.who() + " " + op.kind() + "s " + op.value()).collect(Collectors.joining(", ")));
        System.out.println("   linearizable: " + linearizable(List.copyOf(history), "0"));
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var door = new ServerSocket(LINE, 50, InetAddress.getLoopbackAddress());
        Process p1 = start(FIRST);
        Thread.startVirtualThread(() -> proxy(door));
        Process p2 = start(SECOND, "--replicaof", "127.0.0.1", "" + LINE, "--repl-diskless-sync-delay", "0");
        try (door; Jedis first = new Jedis("127.0.0.1", FIRST); Jedis second = new Jedis("127.0.0.1", SECOND)) {
            while (!second.info("replication").contains("master_link_status:up")) Thread.sleep(50);
            delay = 150;
            test("all reads from the primary ", first, FIRST, FIRST, 50);
            test("reads from both servers    ", first, FIRST, SECOND, 50);

            first.set("n", "0");
            first.waitReplicas(1, 3000);
            cut = true;                                    // the line breaks, and the primary goes on confirming
            int confirmed = 0;
            for (int n = 1; n <= 10; n++) if (first.rpush("orders", "" + n) > 0) confirmed++;
            //@ The failover. The old primary is not asked, because nobody can reach it.
            second.replicaofNoOne();                       // an operator, or a watchman, makes the replica the new primary
            int kept = second.lrange("orders", 0, -1).size();
            System.out.println("failover during a cut: " + confirmed + " orders confirmed, " + kept + " on the new primary");
        } finally {
            p1.destroy();
            p2.destroy();
        }
    }
}
