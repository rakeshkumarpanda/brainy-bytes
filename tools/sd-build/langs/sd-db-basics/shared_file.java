//@note The meeting point is a CyclicBarrier, and the two assistants are two threads of an ExecutorService. Gson reads and writes the JSON file. The text speaks of line 29, which is the line with UPDATE in this version.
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
    //@ A barrier is a meeting point. Both threads must arrive before either goes on.
    static final CyclicBarrier bothHaveRead = new CyclicBarrier(2);    // makes the two assistants act at the same moment
    static Path file;

    static int readStock() throws Exception {
        return JSON.fromJson(Files.readString(file), Stock.class).stock();
    }

    static Void sellFromFile() throws Exception {
        for (int i = 0; i < 5; i++) {
            bothHaveRead.await();
            //@ Read the whole file and pick the number out of it.
            int stock = readStock();
            bothHaveRead.await();
            Path fresh = Path.of(file + "." + Thread.currentThread().threadId());
            Files.writeString(fresh, JSON.toJson(new Stock(stock - 1)));
            //@ Write the new number. Whoever writes last wins, and the other sale disappears.
            Files.move(fresh, file, StandardCopyOption.ATOMIC_MOVE);
        }
        return null;
    }

    static Void sellFromDatabase() throws Exception {
        try (var db = DriverManager.getConnection(JDBC); var sql = db.createStatement()) {
            for (int i = 0; i < 5; i++) {
                bothHaveRead.await();
                //@ We send the change itself, minus one, and not a number that we calculated.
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
            //@ The same two assistants, the same ten sales, now through the database.
            twoAssistants(Main::sellFromDatabase);
            var answer = sql.executeQuery("SELECT stock FROM book");
            answer.next();
            System.out.println("Postgres: 10 books sold, stock went from 100 to " + answer.getInt(1));
        }
    }
}
