// 5.1 Logs, Kafka and brokers
// Program "groups" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.apache.kafka:kafka-clients (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" groups.java (Java 21 or newer).

// One group of consumers on four partitions: who reads what, and what a crash repeats.
import java.time.Duration;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.stream.IntStream;
import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.clients.consumer.OffsetAndMetadata;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.apache.kafka.common.serialization.StringSerializer;

public class Main {
    static final String KAFKA = Optional.ofNullable(System.getenv("SD_KAFKA")).orElse("localhost:9092");

    static KafkaConsumer<String, String> member() {
        Map<String, Object> settings = Map.of("bootstrap.servers", KAFKA, "group.id", "invoices",
            "auto.offset.reset", "earliest", "enable.auto.commit", false,
            "session.timeout.ms", 6000);         //@ If the broker hears nothing for 6 seconds, the member counts as dead. The usual value is 45 seconds.
        var c = new KafkaConsumer<>(settings, new StringDeserializer(), new StringDeserializer());
        c.subscribe(List.of("orders"));
        return c;
    }

    static List<ConsumerRecord<String, String>> take(KafkaConsumer<String, String> c, int count) {
        List<ConsumerRecord<String, String>> got = new ArrayList<>();
        while (got.size() < count) c.poll(Duration.ofMillis(500)).forEach(got::add);
        return got.subList(0, count);
    }

    static List<String> texts(List<ConsumerRecord<String, String>> records) {
        return records.stream().map(ConsumerRecord::value).toList();
    }

    /** This part runs in a process of its own. */
    static void crash() {
        var c = member();
        var first = take(c, 3);
        System.out.println("worker 1 handles " + texts(first));
        c.commitSync(Map.of(new TopicPartition("orders", 0), new OffsetAndMetadata(first.get(1).offset() + 1)));
        Runtime.getRuntime().halt(1);                        // power failure: no goodbye to the broker
    }

    static List<Integer> sizes(List<KafkaConsumer<String, String>> team) {
        return team.stream().map(c -> c.assignment().size()).sorted(Comparator.reverseOrder()).toList();
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && args[0].equals("crash")) crash();
        try (Admin admin = Admin.create(Map.of("bootstrap.servers", KAFKA))) {
            admin.createTopics(List.of(new NewTopic("orders", 4, (short) 1))).all().get();
        }

        List<KafkaConsumer<String, String>> team = new ArrayList<>();
        for (int size : new int[] {1, 2, 4, 5}) {
            while (team.size() < size) team.add(member());
            List<Integer> want = IntStream.range(0, size).mapToObj(i -> 4 / size + (i < 4 % size ? 1 : 0)).toList();
            while (!sizes(team).equals(want)) {
                for (var c : team) c.poll(Duration.ofMillis(50));
            }
            System.out.println(size + " in the group, partitions for each: " + sizes(team));
        }
        for (var c : team) c.close();

        try (var p = new KafkaProducer<>(Map.of("bootstrap.servers", KAFKA), new StringSerializer(), new StringSerializer())) {
            for (int n = 1; n < 7; n++) p.send(new ProducerRecord<>("orders", 0, null, "event " + n));
        }
        var myself = ProcessHandle.current().info();
        List<String> command = new ArrayList<>(List.of(myself.command().orElseThrow()));
        command.addAll(List.of(myself.arguments().orElseThrow()));
        command.add("crash");
        new ProcessBuilder(command).inheritIO().start().waitFor();
        long start = System.nanoTime();
        try (var c = member()) {
            System.out.println("worker 2 handles " + texts(take(c, 4)));
            System.out.printf("worker 2 had to wait about %d seconds%n", Math.round((System.nanoTime() - start) / 3e9) * 3);
        }
    }
}
