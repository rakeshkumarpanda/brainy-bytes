//@note The Java client chooses the partition with a hash function called murmur2, and most other clients use CRC32. This program calculates the partition with CRC32 itself, so that every order lies where the lesson says. Normally you leave the partition out.
// Orders on a real Kafka broker: three partitions, a key, two independent readers, and reading again.
import java.time.Duration;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.zip.CRC32;
import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.apache.kafka.common.serialization.StringSerializer;

public class Main {
    static final String KAFKA = Optional.ofNullable(System.getenv("SD_KAFKA")).orElse("localhost:9092");

    record Row(int partition, long offset, String key, String value) {}

    /** Read as a member of this group until every partition is at its end, then save the positions. */
    static List<Row> readAll(String group) {
        Map<String, Object> settings = Map.of("bootstrap.servers", KAFKA,
            "group.id", group,                    //@ The place of the reader is stored under this name.
            "auto.offset.reset", "earliest",      //@ A group without a saved place starts at the oldest event and not at the newest.
            "enable.auto.commit", false);         //@ We decide ourselves when the place is saved.
        List<Row> seen = new ArrayList<>();
        try (var c = new KafkaConsumer<>(settings, new StringDeserializer(), new StringDeserializer())) {
            c.subscribe(List.of("orders"));
            while (!atEnd(c)) {
                for (var m : c.poll(Duration.ofMillis(200))) seen.add(new Row(m.partition(), m.offset(), m.key(), m.value()));
            }
            //@ Save the place of this group in the broker.
            if (!seen.isEmpty()) c.commitSync();
        }
        seen.sort(Comparator.comparing(Row::partition).thenComparing(Row::offset));
        return seen;
    }

    static boolean atEnd(KafkaConsumer<?, ?> c) {
        //@ A partition has nothing more at the moment when our position is the end of the log.
        return !c.assignment().isEmpty()
            && c.endOffsets(c.assignment()).entrySet().stream().allMatch(end -> c.position(end.getKey()) >= end.getValue());
    }

    static void write(String... events) {
        try (var p = new KafkaProducer<>(Map.of("bootstrap.servers", KAFKA), new StringSerializer(), new StringSerializer())) {
            for (String event : events) {
                String[] parts = event.split(" ");
                CRC32 crc = new CRC32();
                crc.update(parts[0].getBytes());
                //@ The key decides which partition gets the event.
                p.send(new ProducerRecord<>("orders", (int) (crc.getValue() % 3), parts[0], parts[1]));
            }
            //@ send only puts the event into a buffer. flush waits for the answers.
            p.flush();                                       // wait until the broker has everything
        }
    }

    public static void main(String[] args) throws Exception {
        try (Admin admin = Admin.create(Map.of("bootstrap.servers", KAFKA))) {
            //@ The topic consists of three logs.
            admin.createTopics(List.of(new NewTopic("orders", 3, (short) 1))).all().get();
        }
        write("A placed", "B placed", "C placed", "A paid", "B paid", "A sent", "C cancelled", "B sent");

        System.out.println("partition  offset  key  event");
        for (Row r : readAll("invoices")) {
            System.out.printf("%9d  %6d  %-3s  %s%n", r.partition(), r.offset(), r.key(), r.value());
        }

        System.out.println("invoices reads again:    " + readAll("invoices").size() + " events");
        System.out.println("statistics starts late:  " + readAll("statistics").size() + " events");
        write("A returned");
        List<String> more = readAll("invoices").stream()
            .map(r -> "(%d, %d, %s, %s)".formatted(r.partition(), r.offset(), r.key(), r.value())).toList();
        System.out.println("invoices, after one more: " + more);
    }
}
