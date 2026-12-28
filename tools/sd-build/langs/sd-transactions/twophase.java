//@note JDBC reaches the two databases, and the tools of Postgres are started with ProcessBuilder. Every helper opens a connection for one command and closes it again, as separate programs would do.
// A transfer between two real Postgres servers, and a coordinator that dies at the worst moment.
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.PosixFilePermissions;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import org.postgresql.util.PSQLException;

public class Main {
    static final String BIN = System.getenv().getOrDefault("SD_PG_BIN", "/usr/lib/postgresql/16/bin");
    static final String[] PORTS = System.getenv().getOrDefault("SD_PG_PORTS", "5522 5523").split(" ");
    static final List<String> AS = System.getProperty("user.name").equals("root")
            ? List.of("runuser", "-u", "postgres", "--") : List.of();                  // Postgres refuses to run as root
    static Path home;

    enum Bank { DELHI, LONDON }

    static String dir(Bank bank) {
        return home + "/" + bank;
    }

    static void tool(String name, String... args) throws IOException, InterruptedException {
        List<String> command = new ArrayList<>(AS);
        command.add(BIN + "/" + name);
        command.addAll(List.of(args));
        int code = new ProcessBuilder(command).directory(new File("/tmp")).redirectOutput(ProcessBuilder.Redirect.DISCARD).start().waitFor();
        if (code != 0) throw new IOException(name + " failed with exit code " + code);
    }

    static Connection connect(Bank bank) throws SQLException {
        return DriverManager.getConnection("jdbc:postgresql://127.0.0.1:" + PORTS[bank.ordinal()] + "/postgres?user=postgres");
    }

    /** Sends the commands over one connection. */
    static void run(Bank bank, String... commands) throws SQLException {
        try (var c = connect(bank); var s = c.createStatement()) {
            for (String sql : commands) s.execute(sql);
        }
    }

    /** Returns the first column of the answer. */
    static List<String> ask(Bank bank, String sql) throws SQLException {
        try (var c = connect(bank); var s = c.createStatement(); var rows = s.executeQuery(sql)) {
            List<String> found = new ArrayList<>();
            while (rows.next()) found.add(rows.getString(1));
            return found;
        }
    }

    //@ All transactions that have said yes and wait for the decision.
    static List<String> prepared(Bank bank) throws SQLException {
        return ask(bank, "SELECT gid FROM pg_prepared_xacts");
    }

    static int money(Bank bank) throws SQLException {
        return Integer.parseInt(ask(bank, "SELECT money FROM account").getFirst());
    }

    static void show(String text) throws SQLException {
        int delhi = money(Bank.DELHI), london = money(Bank.LONDON);
        System.out.println(text);
        System.out.println("   money {delhi: " + delhi + ", london: " + london + "}, sum " + (delhi + london)
                + ", prepared {delhi: " + prepared(Bank.DELHI) + ", london: " + prepared(Bank.LONDON) + "}");
    }

    /** Phase 1. Do the work and promise. After this, the bank can no longer say no. */
    static void vote(Bank bank, int change, String name) throws SQLException {
        //@ The last command is the yes. It is on the disk now, and the session is free.
        run(bank, "BEGIN", "UPDATE account SET money = money + " + change, "PREPARE TRANSACTION '" + name + "'");
    }

    static void start(Bank bank) throws IOException, InterruptedException, SQLException {
        tool("initdb", "-D", dir(bank), "-U", "postgres", "-A", "trust");
        //@ The normal value of max_prepared_transactions is 0, which means that this feature is off.
        String settings = "port = " + PORTS[bank.ordinal()] + "\nunix_socket_directories = '/tmp'\nmax_prepared_transactions = 10\n";
        Files.writeString(Path.of(dir(bank), "postgresql.auto.conf"), settings, StandardOpenOption.APPEND);
        tool("pg_ctl", "-D", dir(bank), "-w", "-l", dir(bank) + ".log", "start");
        run(bank, "CREATE TABLE account (money int CHECK (money >= 0))", "INSERT INTO account VALUES (100)");
    }

    static void play() throws IOException, InterruptedException, SQLException {
        for (Bank bank : Bank.values()) start(bank);
        show("at the beginning");

        vote(Bank.DELHI, -30, "t1");
        vote(Bank.LONDON, 30, "t1");
        show("both have promised, nothing is visible yet");
        for (Bank bank : Bank.values()) run(bank, "COMMIT PREPARED 't1'");
        show("both have carried it out");

        vote(Bank.LONDON, 500, "t2");
        try {
            vote(Bank.DELHI, -500, "t2");
        } catch (SQLException e) {
            if (!"23514".equals(e.getSQLState())) throw e;        // the number of a broken CHECK rule
            System.out.println("Delhi votes no, there is not enough money");
            run(Bank.LONDON, "ROLLBACK PREPARED 't2'");
        }
        show("so London takes it back");

        List<String> decided = new ArrayList<>();                 // the log of the coordinator, on a disk in real life
        vote(Bank.DELHI, -20, "t3");
        vote(Bank.LONDON, 20, "t3");
        //@ The one line that counts. Whatever is not in the log was never decided.
        decided.add("t3");                                        // the moment of the decision
        run(Bank.DELHI, "COMMIT PREPARED 't3'");
        show("the coordinator dies after telling only Delhi");

        try {
            //@ Do not wait for the lock for ever, only for 300 ms.
            run(Bank.LONDON, "SET lock_timeout = 300", "UPDATE account SET money = money + 1");
        } catch (PSQLException e) {
            if (!"55P03".equals(e.getSQLState())) throw e;        // the number of a lock that was not free in time
            System.out.println("another customer in London: " + e.getServerErrorMessage().getMessage());
        }
        tool("pg_ctl", "-D", dir(Bank.LONDON), "-w", "-m", "immediate", "-l", dir(Bank.LONDON) + ".log", "restart");
        show("London crashes and starts again, and its promise is still there");

        for (Bank bank : Bank.values()) {                         // a new coordinator reads the log
            for (String name : prepared(bank)) {
                //@ Found in the log: commit. Not found: take it back.
                run(bank, (decided.contains(name) ? "COMMIT" : "ROLLBACK") + " PREPARED '" + name + "'");
            }
        }
        show("a new coordinator reads the log and finishes");
    }

    public static void main(String[] args) throws IOException, InterruptedException, SQLException {
        home = Files.createTempDirectory(Path.of("/tmp"), "pg-two-");
        Files.setPosixFilePermissions(home, PosixFilePermissions.fromString("rwxrwxrwx"));
        try {
            play();
        } finally {
            for (Bank bank : Bank.values()) tool("pg_ctl", "-D", dir(bank), "-m", "immediate", "stop");
            try (var files = Files.walk(home)) {
                for (Path file : files.sorted(Comparator.reverseOrder()).toList()) Files.delete(file);    // a folder comes after its files
            }
        }
    }
}
