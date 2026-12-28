//@note The encryption comes from the class Cipher, as in the program of lesson two. The private part is a small JSON text, and Gson writes and reads it.
// A log that nobody may change, a backup that nobody may change, and a customer who wants to be forgotten.
import com.google.gson.Gson;
import java.nio.ByteBuffer;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import org.postgresql.util.PSQLException;

public class Main {
    static Connection db;

    static byte[] random(int size) {
        var bytes = new byte[size];
        new SecureRandom().nextBytes(bytes);
        return bytes;
    }

    static byte[] aes(int mode, byte[] key, byte[] nonce, byte[] text, int customer) throws GeneralSecurityException {
        var cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(mode, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, nonce));
        cipher.updateAAD(("" + customer).getBytes());
        return cipher.doFinal(text);
    }

    static void execute(String sql, Object... values) throws SQLException {
        try (var statement = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) statement.setObject(i + 1, values[i]);
            statement.execute();
        }
    }

    record Person(String name, String street) {}

    record Event(int customer, int cents, byte[] nonce, byte[] secret) {}

    static List<Event> events() throws SQLException {
        var events = new ArrayList<Event>();
        try (var statement = db.createStatement();
             var row = statement.executeQuery("SELECT customer, cents, private FROM events ORDER BY id")) {
            while (row.next()) {
                var box = ByteBuffer.wrap(row.getBytes(3));
                byte[] nonce = new byte[12], secret = new byte[box.remaining() - 12];
                box.get(nonce).get(secret);
                events.add(new Event(row.getInt(1), row.getInt(2), nonce, secret));
            }
        }
        return events;
    }

    static Map<Integer, byte[]> keys() throws SQLException {
        var keys = new HashMap<Integer, byte[]>();
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT customer, key FROM keys")) {
            while (row.next()) keys.put(row.getInt(1), row.getBytes(2));
        }
        return keys;
    }

    static void buy(int customer, Person person, int cents) throws SQLException, GeneralSecurityException {
        byte[] key = keys().get(customer);
        if (key == null) {
            key = random(32);
            execute("INSERT INTO keys VALUES (?, ?)", customer, key);
        }
        byte[] nonce = random(12);
        //@ Only the private part is encrypted.
        byte[] secret = aes(Cipher.ENCRYPT_MODE, key, nonce, new Gson().toJson(person).getBytes(), customer);
        byte[] box = ByteBuffer.allocate(12 + secret.length).put(nonce).put(secret).array();
        execute("INSERT INTO events (customer, cents, private) VALUES (?, ?, ?)", customer, cents, box);
    }

    static void show(List<Event> events, Map<Integer, byte[]> keys) throws GeneralSecurityException {
        for (var e : events) {
            String who = "(forgotten)";
            byte[] key = keys.get(e.customer());
            //@ Without a key the event is still there, but the name is not.
            if (key != null) {
                byte[] text = aes(Cipher.DECRYPT_MODE, key, e.nonce(), e.secret(), e.customer());
                who = new Gson().fromJson(new String(text), Person.class).name();
            }
            System.out.println("   customer " + e.customer() + ": " + e.cents() + " cents, " + who);
        }
    }

    public static void main(String[] args) throws SQLException, GeneralSecurityException {
        db = DriverManager.getConnection(System.getenv("SD_PG_JDBC"));
        //@ A small table with one key for each customer.
        execute("CREATE TABLE keys (customer int PRIMARY KEY, key bytea)");
        execute("CREATE TABLE events (id serial PRIMARY KEY, customer int, cents int, private bytea)");
        //@ The database itself forbids changes of events.
        execute("CREATE FUNCTION no() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'events are never changed'; END $$");
        execute("CREATE TRIGGER fixed BEFORE UPDATE OR DELETE ON events FOR EACH ROW EXECUTE FUNCTION no()");

        buy(1, new Person("Asha", "Lake Road"), 900);
        buy(2, new Person("Ben", "Hill Street"), 400);
        buy(2, new Person("Ben", "Hill Street"), 250);
        //@ What the backup contains: the events, and in the bad case the keys as well.
        var backup = events();
        var backupWithKeys = keys();
        try {
            //@ The simple way is closed.
            execute("DELETE FROM events WHERE customer = 2");
        } catch (PSQLException e) {
            System.out.println("delete the rows: " + e.getServerErrorMessage().getMessage());
        }

        //@ One row is deleted. The events are not touched.
        execute("DELETE FROM keys WHERE customer = 2");
        System.out.println("the live system after the key of customer 2 is destroyed");
        show(events(), keys());
        System.out.println("   sales are still right: " + events().stream().mapToInt(Event::cents).sum() + " cents");
        System.out.println("the old backup, opened with the keys of today");
        show(backup, keys());
        System.out.println("the old backup, if the keys were saved in it as well");
        //@ What happens if the keys were in the same backup.
        show(backup, backupWithKeys);
        db.close();
    }
}
