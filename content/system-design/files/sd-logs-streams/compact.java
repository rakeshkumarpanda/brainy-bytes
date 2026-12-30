// 5.1 Logs, Kafka and brokers
// Program "compact" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.apache.kafka:kafka-clients (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" compact.java (Java 21 or newer).

// A topic that keeps the last value of each key. Prices change, one product is removed.
import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ExecutionException;
import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.apache.kafka.common.serialization.StringSerializer;

public class Main {
    static final String KAFKA = Optional.ofNullable(System.getenv("SD_KAFKA")).orElse("localhost:9092");
    static final KafkaProducer<String, String> p =
        new KafkaProducer<>(Map.of("bootstrap.servers", KAFKA), new StringSerializer(), new StringSerializer());

    static void write(String key, String value) throws ExecutionException, InterruptedException {
        p.send(new ProducerRecord<>("prices", key, value)).get();       // wait for the answer
    }

    static List<String> read() {
        var partition = new TopicPartition("prices", 0);
        List<String> rows = new ArrayList<>();
        try (var c = new KafkaConsumer<>(Map.of("bootstrap.servers", KAFKA), new StringDeserializer(), new StringDeserializer())) {
            c.assign(List.of(partition));
            c.seek(partition, 0);                                       // start at offset 0
            long end = c.endOffsets(List.of(partition)).get(partition);
            while (c.position(partition) < end) {
                for (var m : c.poll(Duration.ofSeconds(1))) {
                    rows.add(m.offset() + ":" + m.key() + "=" + (m.value() != null ? m.value() : "gone"));
                }
            }
        }
        return rows;
    }

    public static void main(String[] args) throws Exception {
        try (Admin admin = Admin.create(Map.of("bootstrap.servers", KAFKA))) {
            var fast = Map.of("cleanup.policy", "compact", "segment.ms", "200", "min.cleanable.dirty.ratio", "0.01");   // for a demo only
            admin.createTopics(List.of(new NewTopic("prices", 1, (short) 1).configs(fast))).all().get();
        }
        String[][] prices = {{"tea", "40"}, {"rice", "90"}, {"tea", "42"}, {"salt", "20"}, {"tea", "45"}, {"rice", "88"},
            {"salt", null}};                                            //@ No value: salt was removed.
        for (String[] price : prices) write(price[0], price[1]);
        System.out.println("before: " + String.join(" ", read()));
        Thread.sleep(500);                                              // let the segment get old enough
        write("milk", "30");                                            // a new segment begins, the old one may be cleaned
        while (read().size() > 5) Thread.sleep(500);
        System.out.println("after:  " + String.join(" ", read()));
        Map<String, String> table = new LinkedHashMap<>();
        for (String row : read()) {
            String[] pair = row.split(":")[1].split("=");
            table.put(pair[0], pair[1]);
        }
        table.values().removeIf("gone"::equals);
        System.out.println("the current prices: " + table);
        p.close();
    }
}
