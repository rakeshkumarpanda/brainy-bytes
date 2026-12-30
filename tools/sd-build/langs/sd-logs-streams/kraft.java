//@note The class Family is the helper from the program before this one, copied into this file.
// Three servers that are brokers and controllers at once. The active controller dies, then a second one.
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;
import java.util.concurrent.ExecutionException;
import java.util.regex.Pattern;
import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.CreateTopicsOptions;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.common.errors.TopicExistsException;

public class Main {
    static final String HOME = System.getenv().getOrDefault("SD_KAFKA_HOME", System.getProperty("user.home") + "/kafka");
    static final int[] PORTS = Arrays.stream(System.getenv().getOrDefault("SD_KAFKA_PORTS", "9192 9193 9194 9195 9196 9197").split(" "))
        .mapToInt(Integer::parseInt).toArray();

    static class Family implements AutoCloseable {
        final Path dir = Files.createTempDirectory("kafka-family-");
        final Map<Integer, Process> running = new LinkedHashMap<>();
        final String address;

        //@ A server can be a broker, a controller or both.
        /** roles: 1 -> "controller", 2 -> "broker", 3 -> "broker,controller" */
        Family(Map<Integer, String> roles) throws IOException, InterruptedException {
            List<Integer> ids = List.copyOf(new TreeSet<>(roles.keySet()));
            int shift = ids.size() < 4 ? 3 : 0;
            List<String> brokers = new ArrayList<>(), voters = new ArrayList<>();
            for (int i = 0; i < ids.size(); i++) {
                String role = roles.get(ids.get(i));
                if (role.contains("broker")) brokers.add("127.0.0.1:" + PORTS[i]);
                if (role.contains("controller")) voters.add(ids.get(i) + "@127.0.0.1:" + PORTS[i + shift]);
            }
            address = String.join(",", brokers);
            for (int i = 0; i < ids.size(); i++) {
                int n = ids.get(i);
                String role = roles.get(n);
                List<String> listeners = new ArrayList<>();
                if (role.contains("broker")) listeners.add("PLAINTEXT://127.0.0.1:" + PORTS[i]);
                if (role.contains("controller")) listeners.add("CONTROLLER://127.0.0.1:" + PORTS[i + shift]);
                //@ The voters are the servers that decide together who leads. The last setting means that we want crashes, no polite goodbyes.
                Files.writeString(conf(n), """
                    process.roles=%s
                    node.id=%d
                    controller.quorum.voters=%s
                    listeners=%s
                    controller.listener.names=CONTROLLER
                    log.dirs=%s/data-%d
                    controlled.shutdown.enable=false
                    """.formatted(role, n, String.join(",", voters), String.join(",", listeners), dir, n));
                //@ Each server gets an empty data folder with the same cluster id.
                tool("kafka-storage.sh", "format", "-t", "c3lzdGVtZGVzaWduMTIzNA", "-c", conf(n).toString());
            }
            for (int n : ids) start(n);
            for (int n : ids) ready(n);
        }

        Path conf(int n) {
            return dir.resolve("server-" + n + ".properties");
        }

        ProcessBuilder script(String logs, String name, String... args) {
            List<String> command = new ArrayList<>(List.of(HOME + "/bin/" + name));
            command.addAll(List.of(args));
            var builder = new ProcessBuilder(command).redirectErrorStream(true);
            builder.environment().putAll(Map.of("KAFKA_HEAP_OPTS", "-Xmx384m -Xms128m", "LOG_DIR", dir + logs));
            return builder;
        }

        String tool(String name, String... args) throws IOException, InterruptedException {
            Process process = script("", name, args).start();
            String text = new String(process.getInputStream().readAllBytes());
            if (process.waitFor() != 0) throw new IOException(text);
            return text;
        }

        void start(int n) throws IOException {
            var out = dir.resolve("out-" + n + ".log").toFile();
            running.put(n, script("/logs-" + n, "kafka-server-start.sh", conf(n).toString()).redirectOutput(out).start());
        }

        void ready(int n) throws IOException, InterruptedException {
            while (!Files.readString(dir.resolve("out-" + n + ".log")).contains("Kafka Server started")) Thread.sleep(200);
        }

        void kill(int n) {
            //@ The process is ended from outside and cannot tidy up.
            running.remove(n).destroyForcibly();                   // like pulling the plug
        }

        @Override
        public void close() throws IOException {
            for (int n : List.copyOf(running.keySet())) kill(n);
            new ProcessBuilder("rm", "-rf", dir.toString()).start();
        }
    }

    record Quorum(int leaderId, int leaderEpoch) {}

    static Quorum quorum(Family family) throws InterruptedException {
        while (true) {
            try {
                //@ This tool of Kafka shows who leads the controllers.
                String text = family.tool("kafka-metadata-quorum.sh", "--bootstrap-server", family.address, "describe", "--status");
                //@ The epoch is the number of the reign. A larger one wins over a smaller one.
                return new Quorum(number(text, "LeaderId"), number(text, "LeaderEpoch"));
            } catch (IOException e) {
                // the tool found nobody who could answer, so ask again
            }
        }
    }

    static int number(String text, String name) {
        return Pattern.compile(name + ":\\s+(\\d+)").matcher(text).results().mapToInt(m -> Integer.parseInt(m.group(1))).findFirst().orElseThrow();
    }

    static String create(Family family, String name) throws InterruptedException {
        long end = System.nanoTime() + 25_000_000_000L;
        while (System.nanoTime() < end) {
            try (Admin admin = Admin.create(Map.of("bootstrap.servers", family.address))) {
                admin.createTopics(List.of(new NewTopic(name, 1, (short) 1)), new CreateTopicsOptions().timeoutMs(6000)).all().get();
                return "created";
            } catch (ExecutionException e) {
                //@ After a time out we do not know whether the topic was made. This error is the proof that it was.
                if (e.getCause() instanceof TopicExistsException) return "created";     // an earlier try had worked, only its answer was lost
            }
        }
        return "no decision in 25 seconds";
    }

    public static void main(String[] args) throws Exception {
        try (var family = new Family(Map.of(1, "broker,controller", 2, "broker,controller", 3, "broker,controller"))) {
            Quorum before = quorum(family);
            System.out.println("a controller leads: " + List.of(1, 2, 3).contains(before.leaderId())
                + "   new topic: " + create(family, "orders"));
            family.kill(before.leaderId());
            Quorum after = quorum(family);
            System.out.println("another one leads: " + (after.leaderId() != before.leaderId())
                + "   epoch went up: " + (after.leaderEpoch() > before.leaderEpoch())
                //@ Two of three are a majority, so decisions go on.
                + "   new topic: " + create(family, "refunds"));
            family.kill(after.leaderId());
            //@ One of three is not.
            System.out.println("one of three left, new topic: " + create(family, "complaints"));
        }
    }
}
