//@note This is the client library of the Kafka project itself. For the crash the program starts itself again as a second process with one argument. The exception ProducerFencedException is the Java name for a writer that was shut out.
// Read orders, write invoices, save the place: all in one Kafka transaction. A crash in the middle, and a zombie.
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.clients.consumer.OffsetAndMetadata;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.KafkaException;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.apache.kafka.common.serialization.StringSerializer;

public class Main {
    static final String KAFKA = System.getenv().getOrDefault("SD_KAFKA", "localhost:9092");
    static final TopicPartition ORDERS = new TopicPartition("orders", 0), INVOICES = new TopicPartition("invoices", 0);

    static KafkaProducer<String, String> writer() {
        Map<String, Object> settings = Map.of("bootstrap.servers", KAFKA,
            "transactional.id", "invoice-maker");                //@ The name that survives a restart. It is not the producer id.
        var p = new KafkaProducer<>(settings, new StringSerializer(), new StringSerializer());
        //@ Ends an open transaction of the same name and shuts out older writers.
        p.initTransactions();                                    // ends what an earlier writer of this name left open
        return p;
    }

    static int makeInvoices(int crashAfter) {
        Map<String, Object> settings = Map.of("bootstrap.servers", KAFKA, "group.id", "invoice-maker",
            "auto.offset.reset", "earliest", "session.timeout.ms", 6000,
            "enable.auto.commit", false);                        //@ The place must be saved inside the transaction and nowhere else.
        int done = 0;
        try (var p = writer(); var c = new KafkaConsumer<>(settings, new StringDeserializer(), new StringDeserializer())) {
            c.subscribe(List.of("orders"));
            long end = c.endOffsets(List.of(ORDERS)).get(ORDERS);
            while (!c.assignment().contains(ORDERS) || c.position(ORDERS) < end) {
                for (var m : c.poll(Duration.ofSeconds(1))) {
                    //@ From here everything belongs together.
                    p.beginTransaction();
                    p.send(new ProducerRecord<>("invoices", m.value().replace("order", "invoice")));
                    p.flush();                                   // the invoice is in the log now
                    //@ The invoice is written, the place is not saved, the program is gone.
                    if (done == crashAfter) Runtime.getRuntime().halt(1);
                    var place = Map.of(ORDERS, new OffsetAndMetadata(m.offset() + 1));
                    //@ The new place of the group becomes a part of the transaction.
                    p.sendOffsetsToTransaction(place, c.groupMetadata());
                    p.commitTransaction();
                    done++;
                }
            }
        }
        return done;
    }

    static List<String> read(String level) {
        Map<String, Object> settings = Map.of("bootstrap.servers", KAFKA,
            "isolation.level", level);                           //@ The reader decides whether it cares.
        List<String> rows = new ArrayList<>();
        try (var c = new KafkaConsumer<>(settings, new StringDeserializer(), new StringDeserializer())) {
            c.assign(List.of(INVOICES));
            c.seek(INVOICES, 0);
            long end = c.endOffsets(List.of(INVOICES)).get(INVOICES);
            while (c.position(INVOICES) < end) {
                for (var m : c.poll(Duration.ofSeconds(1))) rows.add(m.value());
            }
        }
        return rows;
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && args[0].equals("crash")) makeInvoices(1);

        try (Admin admin = Admin.create(Map.of("bootstrap.servers", KAFKA))) {
            admin.createTopics(Set.of(new NewTopic("orders", 1, (short) 1), new NewTopic("invoices", 1, (short) 1))).all().get();
        }
        try (var p = new KafkaProducer<>(Map.of("bootstrap.servers", KAFKA), new StringSerializer(), new StringSerializer())) {
            for (int n = 1; n <= 3; n++) p.send(new ProducerRecord<>("orders", "order " + n));
        }

        var myself = ProcessHandle.current().info();
        List<String> command = new ArrayList<>(List.of(myself.command().orElseThrow()));
        command.addAll(List.of(myself.arguments().orElseThrow()));
        command.add("crash");
        new ProcessBuilder(command).inheritIO().start().waitFor();
        System.out.println("the first maker crashed at order 2");
        System.out.println("the second maker did " + makeInvoices(-1) + " orders");
        System.out.println("read_uncommitted sees: " + read("read_uncommitted"));
        System.out.println("read_committed sees:   " + read("read_committed"));

        var old = writer();
        old.beginTransaction();
        old.send(new ProducerRecord<>("invoices", "invoice from a zombie"));
        old.flush();
        //@ A second writer with the same name. From now on the first one is a zombie.
        var fresh = writer();                                    // the same name: the old one must stop
        try {
            old.commitTransaction();
        } catch (KafkaException e) {
            System.out.println("the old writer wants to commit: " + e.getClass().getSimpleName());
        }
        System.out.println("read_committed sees:   " + read("read_committed").size() + " invoices");
        fresh.close();
        old.close();
    }
}
