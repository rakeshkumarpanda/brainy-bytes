// 3.1 Database basics for design
// Program "shared_file" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" shared_file.java (Java 21 or newer).

// Two shop assistants sell the same book at the same moment, five times. First the stock is a number in a file,
// then it is a row in Postgres.
import com.google.gson.Gson;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.sql.DriverManager;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;

public class Main {
    record Stock(int stock) {}

    static final String JDBC = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final Gson JSON = new Gson();
    static final CyclicBarrier bothHaveRead = new CyclicBarrier(2);    // makes the two assistants act at the same moment
    static Path file;

    static int readStock() throws Exception {
        return JSON.fromJson(Files.readString(file), Stock.class).stock();
    }

    static Void sellFromFile() throws Exception {
        for (int i = 0; i < 5; i++) {
            bothHaveRead.await();
            int stock = readStock();
            bothHaveRead.await();
            Path fresh = Path.of(file + "." + Thread.currentThread().threadId());
            Files.writeString(fresh, JSON.toJson(new Stock(stock - 1)));
            Files.move(fresh, file, StandardCopyOption.ATOMIC_MOVE);
        }
        return null;
    }

    static Void sellFromDatabase() throws Exception {
        try (var db = DriverManager.getConnection(JDBC); var sql = db.createStatement()) {
            for (int i = 0; i < 5; i++) {
                bothHaveRead.await();
                sql.executeUpdate("UPDATE book SET stock = stock - 1 WHERE title = 'Dune'");
            }
        }
        return null;
    }

    static void twoAssistants(Callable<Void> job) throws Exception {
        try (var people = Executors.newFixedThreadPool(2)) {
            for (var done : people.invokeAll(List.of(job, job))) done.get();     // get reports an error of the thread
        }
    }

    public static void main(String[] args) throws Exception {
        file = Files.createTempDirectory("shop").resolve("stock.json");
        Files.writeString(file, JSON.toJson(new Stock(100)));
        twoAssistants(Main::sellFromFile);
        System.out.println("file:     10 books sold, stock went from 100 to " + readStock());

        try (var db = DriverManager.getConnection(JDBC); var sql = db.createStatement()) {
            sql.execute("CREATE TABLE book (title text, stock integer)");
            sql.execute("INSERT INTO book VALUES ('Dune', 100)");
            twoAssistants(Main::sellFromDatabase);
            var answer = sql.executeQuery("SELECT stock FROM book");
            answer.next();
            System.out.println("Postgres: 10 books sold, stock went from 100 to " + answer.getInt(1));
        }
    }
}
