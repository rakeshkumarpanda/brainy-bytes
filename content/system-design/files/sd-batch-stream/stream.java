// 5.4 Batch and stream processing
// Program "stream" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and org.apache.kafka:kafka-clients and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" stream.java (Java 21 or newer).

// A stream job on a real Kafka: sums per minute of event time. It is killed twice and must still be right.
import com.google.gson.Gson;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.time.Duration;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.Random;
import java.util.TreeMap;
import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.apache.kafka.common.serialization.StringSerializer;

public class Main {
    record Sale(int at, int rupees) {}
    record State(Map<Integer, Long> place, Map<Integer, Integer> seen, TreeMap<Integer, Integer> open) {}

    static final Map<String, Object> KAFKA = Map.of("bootstrap.servers", System.getenv().getOrDefault("SD_KAFKA", "localhost:9092"));
    static final int PARTITIONS = 2, SLACK = 8;                  // an event may be 8 seconds late in its partition
    static final Gson JSON = new Gson();
    static Connection db;

    /** Gives the events of one partition one after another, from a place up to the end. */
    static class Reader {
        final KafkaConsumer<String, String> c = new KafkaConsumer<>(KAFKA, new StringDeserializer(), new StringDeserializer());
        final TopicPartition partition;
        final long end;
        final Queue<ConsumerRecord<String, String>> ready = new ArrayDeque<>();

        Reader(int p, long place) {
            partition = new TopicPartition("sales", p);
            c.assign(List.of(partition));
            c.seek(partition, place);
            end = c.endOffsets(List.of(partition)).get(partition);
        }

        /** The next event, or null at the end. */
        ConsumerRecord<String, String> next() {
            while (ready.isEmpty() && c.position(partition) < end) c.poll(Duration.ofSeconds(1)).forEach(ready::add);
            if (ready.isEmpty()) c.close();
            return ready.poll();
        }
    }

    static void execute(String sql, Object... values) throws SQLException {
        try (var statement = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) statement.setObject(i + 1, values[i]);
            statement.execute();
        }
    }

    static State lastCheckpoint() throws SQLException {
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT state FROM checkpoint")) {
            return row.next() ? JSON.fromJson(row.getString(1), State.class) : new State(new TreeMap<>(), new TreeMap<>(), new TreeMap<>());
        }
    }

    /** Read, add up, and every 200 events write a checkpoint: state, places and results. */
    static void job(boolean safe, int dieAfter) throws SQLException {
        db.setAutoCommit(false);
        State s = lastCheckpoint();
        Queue<Reader> readers = new ArrayDeque<>();
        for (int p = 0; p < PARTITIONS; p++) readers.add(new Reader(p, s.place().getOrDefault(p, 0L)));
        int done = 0;
        while (!readers.isEmpty()) {
            Reader reader = readers.remove();                    // the partitions take turns
            var message = reader.next();
            if (message == null) continue;                       // this partition has nothing more
            readers.add(reader);
            Sale event = JSON.fromJson(message.value(), Sale.class);
            s.open().merge(event.at() - event.at() % 60, event.rupees(), Integer::sum);
            s.seen().merge(message.partition(), event.at(), Integer::max);
            s.place().put(message.partition(), message.offset() + 1);
            if (s.seen().size() == PARTITIONS) close(s, Collections.min(s.seen().values()) - SLACK, safe);     // the watermark
            done++;
            if (done == dieAfter) Runtime.getRuntime().halt(1);
            if (done % 200 == 0) save(s);
        }
        close(s, Integer.MAX_VALUE, safe);
        save(s);
    }

    static void close(State s, int mark, boolean safe) throws SQLException {
        while (!s.open().isEmpty() && s.open().firstKey() <= mark - 60) {
            var window = s.open().pollFirstEntry();
            execute("INSERT INTO result VALUES (?, ?) ON CONFLICT (minute) DO UPDATE SET rupees = result.rupees + excluded.rupees",
                window.getKey(), window.getValue());
        }
        if (!safe) db.commit();                                  // results at once, state later: two moments
    }

    static void save(State s) throws SQLException {
        execute("DELETE FROM checkpoint");
        execute("INSERT INTO checkpoint VALUES (?::jsonb)", JSON.toJson(s));
        db.commit();                                             // results, places and state become valid together
    }

    static Map<Integer, Integer> writeSales() throws Exception {
        try (Admin admin = Admin.create(KAFKA)) {
            admin.createTopics(List.of(new NewTopic("sales", PARTITIONS, (short) 1))).all().get();
        }
        var random = new Random(5);
        Map<Integer, Integer> right = new TreeMap<>();
        try (var producer = new KafkaProducer<>(KAFKA, new StringSerializer(), new StringSerializer())) {
            for (int n = 0; n < 3000; n++) {
                var sale = new Sale(Math.max(0, n / 5 - random.nextInt(8)), random.nextInt(1, 100));     // up to 7 seconds out of order
                right.merge(sale.at() - sale.at() % 60, sale.rupees(), Integer::sum);
                producer.send(new ProducerRecord<>("sales", n % PARTITIONS, null, JSON.toJson(sale)));
            }
        }
        return right;
    }

    static int sum(Map<Integer, Integer> counts) {
        return counts.values().stream().mapToInt(Integer::intValue).sum();
    }

    static void run(String how, Map<Integer, Integer> right) throws Exception {
        execute("DROP TABLE IF EXISTS checkpoint, result");
        execute("CREATE TABLE checkpoint (state jsonb)");
        execute("CREATE TABLE result (minute int PRIMARY KEY, rupees int)");
        var myself = ProcessHandle.current().info();
        for (int dieAfter : new int[] {990, 790, 0}) {
            List<String> command = new ArrayList<>(List.of(myself.command().orElseThrow()));
            command.addAll(List.of(myself.arguments().orElseThrow()));
            command.addAll(List.of(how, String.valueOf(dieAfter)));
            new ProcessBuilder(command).inheritIO().start().waitFor();
        }
        Map<Integer, Integer> got = new TreeMap<>();
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT minute, rupees FROM result")) {
            while (row.next()) got.put(row.getInt(1), row.getInt(2));
        }
        List<String> wrong = new ArrayList<>();
        right.forEach((minute, rupees) -> {
            int off = got.getOrDefault(minute, 0) - rupees;
            if (off != 0) wrong.add("%d: %+d".formatted(minute / 60, off));
        });
        System.out.printf("%-9s %d rupees, wrong minutes: %s%n", how, sum(got), wrong);
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        if (args.length == 2) {
            job(args[0].equals("safe"), Integer.parseInt(args[1]));
            return;
        }
        Map<Integer, Integer> right = writeSales();
        System.out.println("a batch run over everything: " + sum(right) + " rupees in " + right.size() + " minutes");
        run("careless", right);
        run("safe", right);
        db.close();
    }
}
