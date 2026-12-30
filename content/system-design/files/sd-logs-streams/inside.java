// 5.1 Logs, Kafka and brokers
// Program "inside" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.apache.kafka:kafka-clients (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" inside.java (Java 21 or newer).

// What a partition is on the disk, and what sending in batches is worth.
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.regex.MatchResult;
import java.util.regex.Pattern;
import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.config.ConfigResource;
import org.apache.kafka.common.serialization.StringSerializer;

public class Main {
    static final String KAFKA = Optional.ofNullable(System.getenv("SD_KAFKA")).orElse("localhost:9092");
    static final String HOME = Optional.ofNullable(System.getenv("SD_KAFKA_HOME")).orElse(System.getProperty("user.home") + "/kafka");

    static KafkaProducer<String, String> producer(int lingerMs) {
        Map<String, Object> settings = Map.of("bootstrap.servers", KAFKA,
            "linger.ms", lingerMs,                 //@ Wait up to 5 ms for more events before a batch leaves.
            "batch.size", 1_000_000);              // the Java client packs only 16 KB into a batch if you do not ask for more
        return new KafkaProducer<>(settings, new StringSerializer(), new StringSerializer());
    }

    static String tool(String name, String... args) throws Exception {
        List<String> command = new ArrayList<>(List.of(HOME + "/bin/" + name));
        command.addAll(List.of(args));
        Process process = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        return new String(process.getInputStream().readAllBytes());
    }

    public static void main(String[] args) throws Exception {
        String folder;
        try (Admin admin = Admin.create(Map.of("bootstrap.servers", KAFKA))) {
            admin.createTopics(List.of(
                new NewTopic("views", 1, (short) 1).configs(Map.of("segment.bytes", "4194304")),      //@ Small files of 4 MB, so that we get to see several.
                new NewTopic("single", 1, (short) 1))).all().get();
            var box = new ConfigResource(ConfigResource.Type.BROKER, "1");
            folder = admin.describeConfigs(List.of(box)).all().get().get(box).get("log.dirs").value();
        }
        String event = "%-100s".formatted("{\"page\": \"/product/88\", \"user\": \"u-1042\", \"country\": \"IN\", \"ms\": 1735123456789}");

        double together, alone;
        try (var p = producer(5)) {
            long start = System.nanoTime();
            for (int n = 0; n < 100_000; n++) p.send(new ProducerRecord<>("views", event));
            p.flush();
            together = 100_000 / ((System.nanoTime() - start) / 1e9);
        }
        try (var p = producer(0)) {
            long start = System.nanoTime();
            for (int n = 0; n < 2_000; n++) {
                p.send(new ProducerRecord<>("single", event)).get();     // wait for the answer after each single event
            }
            alone = 2_000 / ((System.nanoTime() - start) / 1e9);
        }
        System.out.printf("one by one %,.0f per second, in batches %,.0f per second%n", alone, together);

        try (var files = Files.list(Path.of(folder, "views-0"))) {
            for (Path path : files.sorted().toList()) {
                String name = path.getFileName().toString();
                if (name.endsWith(".log") || name.endsWith(".index")) System.out.printf("%-28s %,10d bytes%n", name, Files.size(path));
            }
        }
        String text = tool("kafka-dump-log.sh", "--files", folder + "/views-0/00000000000000000000.log");
        System.out.println(Pattern.compile("baseOffset: \\d+ lastOffset: \\d+ count: \\d+").matcher(text)
            .results().map(MatchResult::group).toList().get(1));
    }
}
