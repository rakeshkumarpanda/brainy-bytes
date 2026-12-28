//@note Kafka runs in a Java machine of its own, and the program only starts its scripts. The other programs of this chapter that need several brokers carry the same class with them, so that each file runs on its own.
// Starts and stops a small family of Kafka servers on this machine.
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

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

    public static void main(String[] args) throws Exception {
        try (var family = new Family(Map.of(1, "broker,controller"))) {
            System.out.println("a Kafka server is ready at " + family.address);
        }
        System.out.println("stopped, and its files are gone");
    }
}
