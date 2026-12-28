//@note The database is reached with JDBC, and the log with the client library of the Kafka project itself. The method get on the result of send waits until the broker has answered.
// An order must be in the database and an event about it in the log. The shop crashes between the two at order 2.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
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
    static class Crash extends Exception {}

    interface Way {
        void place(int order, boolean crash, String topic) throws Exception;
    }

    static final Map<String, Object> KAFKA = Map.of("bootstrap.servers", System.getenv().getOrDefault("SD_KAFKA", "localhost:9092"));
    static Connection db;
    static KafkaProducer<String, String> producer;

    static void execute(String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    static void save(int order) throws SQLException {
        execute("INSERT INTO orders VALUES (" + order + ")");
    }

    static void send(String topic, int order) throws ExecutionException, InterruptedException {
        producer.send(new ProducerRecord<>(topic, String.valueOf(order), "order " + order + " placed")).get();
    }

    //@ The common way. It works in every test.
    static void databaseFirst(int order, boolean crash, String topic) throws Exception {
        save(order);
        if (crash) throw new Crash();
        send(topic, order);
    }

    //@ The same two steps, turned round.
    static void logFirst(int order, boolean crash, String topic) throws Exception {
        send(topic, order);
        if (crash) throw new Crash();
        save(order);
    }

    static void withOutbox(int order, boolean crash, String topic) throws Exception {
        //@ One transaction for the order and the note.
        db.setAutoCommit(false);                            // the order and the note about it, together
        //@ An id for the reader, a key for the partition, and the event itself.
        try (var note = db.prepareStatement("INSERT INTO outbox (id, key, event) VALUES (?, ?, ?)")) {
            save(order);
            if (crash) throw new Crash();
            note.setObject(1, UUID.randomUUID());
            note.setString(2, String.valueOf(order));
            note.setString(3, "order " + order + " placed");
            note.executeUpdate();
            db.commit();
        } finally {
            db.rollback();                                  // does nothing after a commit
            db.setAutoCommit(true);
        }
    }

    /** Carry the notes from the table to the log, oldest first. Run it again and again. */
    static void relay(String topic) throws SQLException {
        db.setAutoCommit(false);
        //@ Lock the rows, so that a second relay cannot take the same ones.
        try (var find = db.prepareStatement("SELECT nr, id, key, event FROM outbox ORDER BY nr LIMIT 100 FOR UPDATE");
             var row = find.executeQuery();
             var delete = db.prepareStatement("DELETE FROM outbox WHERE nr = ?")) {
            while (row.next()) {
                var record = new ProducerRecord<>(topic, row.getString("key"), row.getString("event"));
                record.headers().add("id", row.getString("id").getBytes());
                producer.send(record);
                delete.setLong(1, row.getLong("nr"));
                delete.addBatch();
            }
            //@ Wait until Kafka has confirmed everything.
            producer.flush();                               // first the log has them for certain
            //@ Only now the notes may go. A crash one line above sends them again.
            delete.executeBatch();
            db.commit();
        } finally {
            db.setAutoCommit(true);
        }
    }

    static List<Integer> events(String topic) {
        var partition = new TopicPartition(topic, 0);
        List<Integer> found = new ArrayList<>();
        try (var c = new KafkaConsumer<>(KAFKA, new StringDeserializer(), new StringDeserializer())) {
            c.assign(List.of(partition));
            c.seek(partition, 0);
            long end = c.endOffsets(List.of(partition)).get(partition);
            while (c.position(partition) < end) {
                for (var m : c.poll(Duration.ofSeconds(1))) found.add(Integer.valueOf(m.key()));
            }
        }
        return found;
    }

    static List<Integer> orders() throws SQLException {
        List<Integer> ids = new ArrayList<>();
        try (var find = db.createStatement(); var row = find.executeQuery("SELECT id FROM orders ORDER BY id")) {
            while (row.next()) ids.add(row.getInt(1));
        }
        return ids;
    }

    static List<Integer> minus(List<Integer> all, List<Integer> others) {
        return all.stream().filter(order -> !others.contains(order)).toList();
    }

    static void run(Admin admin, String topic, Way way) throws Exception {
        admin.createTopics(List.of(new NewTopic(topic, 1, (short) 1))).all().get();
        execute("DROP TABLE IF EXISTS orders, outbox");
        execute("CREATE TABLE orders (id int PRIMARY KEY)");
        execute("CREATE TABLE outbox (nr bigint GENERATED ALWAYS AS IDENTITY, id uuid, key text, event text)");
        for (int order = 1; order <= 3; order++) {
            try {
                way.place(order, order == 2, topic);
            } catch (Crash e) {
                // the program ends here in real life, and is started again for the next order
            }
        }
        relay(topic);                                       // finds notes only if somebody wrote some
        List<Integer> inDb = orders(), inLog = events(topic);
        System.out.printf("%-15s database %s  log %s  without an event: %s  about nothing: %s%n",
            topic, inDb, inLog, minus(inDb, inLog), minus(inLog, inDb));
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        producer = new KafkaProducer<>(KAFKA, new StringSerializer(), new StringSerializer());
        try (Admin admin = Admin.create(KAFKA)) {
            run(admin, "databaseFirst", Main::databaseFirst);
            run(admin, "logFirst", Main::logFirst);
            run(admin, "withOutbox", Main::withOutbox);
        }
        producer.close();
        db.close();
    }
}
