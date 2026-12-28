//@note The class Family is the helper from the program before this one, copied into this file.
// One partition on three brokers. Brokers die one after another, and the topic asks for two copies of each write.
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
import java.util.stream.Stream;
import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.protocol.Errors;
import org.apache.kafka.common.serialization.StringSerializer;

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

    record State(int leader, int inSync) {}

    static Family family;
    static Admin admin;

    static State state() throws InterruptedException {
        while (true) {                     // a dead broker does not answer, and a new topic takes a moment, so ask again
            try {
                var p = admin.describeTopics(List.of("payments")).allTopicNames().get().get("payments").partitions().getFirst();
                return new State(p.leader() == null ? -1 : p.leader().id(), p.isr().size());
            } catch (ExecutionException e) {
                Thread.sleep(100);
            }
        }
    }

    static void waitUntil(int copies) throws InterruptedException {
        for (State now = state(); now.inSync() != copies || now.leader() == -1; now = state()) Thread.sleep(200);
    }

    static void write(String text, String acks) throws InterruptedException {
        Map<String, Object> settings = Map.of("bootstrap.servers", family.address, "acks", acks,
            "enable.idempotence", false, "retries", 0, "request.timeout.ms", 4000,
            "delivery.timeout.ms", 5000);         //@ Give up after five seconds, so that a refusal becomes visible. A real producer would go on trying for two minutes.
        String answer;
        try (var p = new KafkaProducer<>(settings, new StringSerializer(), new StringSerializer())) {
            //@ The broker answers with an offset or an error name.
            answer = "saved at offset " + p.send(new ProducerRecord<>("payments", text)).get().offset();
        } catch (ExecutionException e) {
            answer = Errors.forException(e.getCause()).name();
        }
        System.out.println("in sync " + state().inSync() + " of 3   write with acks=" + acks + ": " + answer);
    }

    static void play() throws Exception {
        //@ Three copies, and each confirmed write must be on two of them.
        var topic = new NewTopic("payments", 1, (short) 3).configs(Map.of("min.insync.replicas", "2"));
        admin.createTopics(List.of(topic)).all().get();

        waitUntil(3);
        write("first", "all");
        int firstLeader = state().leader();
        int[] others = Stream.of(1, 2, 3).filter(n -> n != firstLeader).mapToInt(n -> n).toArray();
        int follower = others[0], other = others[1];

        //@ First a follower dies.
        family.kill(follower);
        waitUntil(2);
        write("second", "all");

        //@ Then the leader. Only one broker is left.
        family.kill(firstLeader);
        waitUntil(1);
        System.out.println("the leader died, a follower took over: " + (state().leader() == other));
        write("third", "all");
        //@ The same event without the promise.
        write("third", "1");

        //@ The old leader comes back and must follow now.
        family.start(firstLeader);
        waitUntil(2);
        System.out.println("the old leader is back, as a follower: " + (state().leader() == other));
        write("fourth", "all");
    }

    public static void main(String[] args) throws Exception {
        try (var servers = new Family(Map.of(1, "broker", 2, "broker", 3, "broker", 9, "controller"));
             var client = Admin.create(Map.of("bootstrap.servers", servers.address, "default.api.timeout.ms", 3000, "request.timeout.ms", 2000))) {
            family = servers;
            admin = client;
            play();
        }
    }
}
