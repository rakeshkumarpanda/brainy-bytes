//@note Jedis has its own client for clusters, which hides all redirections. Here three plain connections send the commands with sendCommand, so we see the raw answers. Redis itself calls the errors MOVED, ASK and CROSSSLOT.
// A real Redis Cluster of three servers. We look at the slots, at the redirections, and move one slot while it is in use.
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.regex.Pattern;
import java.util.stream.IntStream;
import java.util.stream.Stream;
import redis.clients.jedis.Jedis;
import redis.clients.jedis.exceptions.JedisConnectionException;
import redis.clients.jedis.exceptions.JedisDataException;

public class Main {
    static final int FIRST = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final List<Integer> PORTS = List.of(FIRST, FIRST + 1, FIRST + 2);
    static List<Jedis> nodes;

    /** Only the part in curly brackets counts, if there is one. */
    static int slot(String key) {
        var brackets = Pattern.compile("\\{(.+?)}").matcher(key);
        String part = brackets.find() ? brackets.group(1) : key;
        //@ This check number is called CRC16. It takes a few lines by hand, and the result matches Redis.
        int crc = 0;
        for (byte b : part.getBytes(StandardCharsets.UTF_8)) {
            crc ^= (b & 0xff) << 8;
            for (int bit = 0; bit < 8; bit++) crc = ((crc & 0x8000) != 0 ? crc << 1 ^ 0x1021 : crc << 1) & 0xffff;
        }
        return crc % 16384;
    }

    /** Send a command as it is, without the help of a cluster client. */
    static String send(int node, Object... command) {
        String[] rest = Stream.of(command).skip(1).map(String::valueOf).toArray(String[]::new);
        Object answer = nodes.get(node).sendCommand(command[0].toString()::getBytes, rest);
        return answer instanceof byte[] text ? new String(text, StandardCharsets.UTF_8) : String.valueOf(answer);
    }

    /** The same, and an error is shown as an answer. */
    static String ask(int node, Object... command) {
        try {
            return send(node, command);
        } catch (JedisDataException e) {
            String text = e.getMessage();
            for (int i = 0; i < 3; i++) text = text.replace("127.0.0.1:" + PORTS.get(i), "server " + i);
            return text;
        }
    }

    static Jedis connect(int port) throws InterruptedException {
        while (true) {
            Jedis node = new Jedis("127.0.0.1", port);
            try {
                node.ping();
                return node;
            } catch (JedisConnectionException e) {
                node.close();
                Thread.sleep(50);                   // the server is still starting
            }
        }
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        Path folder = Files.createTempDirectory("cluster-");
        List<Process> servers = new ArrayList<>();
        try {
            for (int port : PORTS) {
                Path home = Files.createDirectory(folder.resolve(String.valueOf(port)));
                servers.add(new ProcessBuilder("redis-server", "--port", String.valueOf(port), "--bind", "127.0.0.1",
                        //@ Each server now knows that it is one of several.
                        "--cluster-enabled", "yes", "--dir", home.toString(), "--save", "")
                        .redirectOutput(ProcessBuilder.Redirect.DISCARD).start());
            }
            nodes = new ArrayList<>();
            for (int port : PORTS) nodes.add(connect(port));
            for (int i = 0; i < 3; i++) {
                //@ Slots 0 to 5461 go to the first server, and so on.
                send(i, "CLUSTER", "ADDSLOTSRANGE", i * 5462, Math.min(i * 5462 + 5461, 16383));
                send(i, "CLUSTER", "SET-CONFIG-EPOCH", i + 1);
                send(0, "CLUSTER", "MEET", "127.0.0.1", PORTS.get(i));
            }
            for (int i = 0; i < 3; i++) {
                while (!send(i, "CLUSTER", "INFO").contains("cluster_state:ok")) Thread.sleep(100);
            }
            List<String> ids = IntStream.range(0, 3).mapToObj(i -> send(i, "CLUSTER", "MYID")).toList();

            System.out.println("slot of basket:42 by hand " + slot("basket:42") + " and by Redis " + send(0, "CLUSTER", "KEYSLOT", "basket:42"));
            int home = slot("basket:42") / 5462, wrong = (home + 1) % 3;
            System.out.println("asking server " + wrong + " -> " + ask(wrong, "SET", "basket:42", "milk"));
            System.out.println("asking server " + home + " -> " + ask(home, "SET", "basket:42", "milk"));
            int other = slot("user:42:name") / 5462;
            System.out.println("two keys at once:    " + ask(other, "MSET", "user:42:name", "Asha", "user:42:city", "Pune"));
            int same = slot("{user:42}"), from = same / 5462, to = (from + 1) % 3;
            System.out.println("with a common part:  " + ask(from, "MSET", "{user:42}:name", "Asha", "{user:42}:city", "Pune") + " in slot " + same);

            System.out.println("moving slot " + same + " from server " + from + " to server " + to);
            //@ The new home gets ready to accept keys of this slot.
            send(to, "CLUSTER", "SETSLOT", same, "IMPORTING", ids.get(from));
            //@ The old home goes on answering for the keys that it still has.
            send(from, "CLUSTER", "SETSLOT", same, "MIGRATING", ids.get(to));
            send(from, "MIGRATE", "127.0.0.1", PORTS.get(to), "{user:42}:name", 0, 1000);
            System.out.println("   city, not moved yet: " + ask(from, "GET", "{user:42}:city"));
            System.out.println("   name, already gone:  " + ask(from, "GET", "{user:42}:name"));
            send(from, "MIGRATE", "127.0.0.1", PORTS.get(to), "{user:42}:city", 0, 1000);
            //@ The list on the wall is corrected.
            for (int i : new int[] {to, from}) send(i, "CLUSTER", "SETSLOT", same, "NODE", ids.get(to));
            System.out.println("   after the move:      " + ask(from, "GET", "{user:42}:name"));
            System.out.println("   the new home says:   " + ask(to, "GET", "{user:42}:name"));
            nodes.forEach(Jedis::close);
        } finally {
            for (Process server : servers) server.destroyForcibly().waitFor();
            try (var files = Files.walk(folder)) {
                files.sorted(Comparator.reverseOrder()).map(Path::toFile).forEach(File::delete);
            }
        }
    }
}
