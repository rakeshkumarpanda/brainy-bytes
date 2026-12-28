//@note The program starts itself again as a second process, with the same command and two more arguments, and reads what the worker prints. A thread would not do here, because the operating system freezes a whole process.
// A lock with a time limit, a worker that is really frozen, and a storage that can or cannot count.
import java.io.BufferedReader;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import redis.clients.jedis.RedisClient;

public class Main {
    static final String GET_LOCK = """
            //@ Only if nobody has the lock, and with an end after so many milliseconds.
            if redis.call('SET', KEYS[1], ARGV[1], 'NX', 'PX', ARGV[2]) then
              //@ The number goes up with every lock, in the same step as the lock itself.
              return redis.call('INCR', 'token')
            end
            return 0
            """;
    static final String CHECKED_WRITE = """
            local newest = tonumber(redis.call('HGET', KEYS[1], 'token') or '0')
            //@ The storage does the check and the write in one step, so nothing can come in between.
            if tonumber(ARGV[1]) < newest then return 0 end
            redis.call('HSET', KEYS[1], 'token', ARGV[1], 'text', ARGV[2])
            return 1
            """;

    static RedisClient db;

    /** Runs in a process of its own. Its parent reads what it prints. */
    static void worker(String name, boolean checked) throws InterruptedException {
        long token = (long) db.eval(GET_LOCK, List.of("lock"), List.of(name, "300"));       // the lock lives for 300 ms
        System.out.println(token);
        if (token == 0) {
            System.out.println("no lock, no write");
            return;
        }
        Thread.sleep(50);                                                                   // prepare the new text
        String text = "written by " + name;
        boolean ok = checked
                ? (long) db.eval(CHECKED_WRITE, List.of("file"), List.of("" + token, text)) == 1
                : db.hset("file", "text", text) >= 0;
        System.out.println(ok ? "saved" : "refused");
    }

    static Process start(String name, boolean checked) throws IOException {
        var myself = ProcessHandle.current().info();
        List<String> command = new ArrayList<>(List.of(myself.command().orElseThrow()));
        command.addAll(List.of(myself.arguments().orElseThrow()));
        command.addAll(List.of(name, "" + checked));
        return new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.INHERIT).start();
    }

    static void signal(String name, Process process) throws IOException, InterruptedException {
        new ProcessBuilder("kill", "-" + name, "" + process.pid()).start().waitFor();
    }

    static void story(boolean checked) throws IOException, InterruptedException {
        db.flushDB();
        Process asha = start("Asha", checked);
        BufferedReader ashaSays = asha.inputReader();
        System.out.println("   Asha gets the lock, token " + ashaSays.readLine());
        //@ The operating system freezes the process between two lines.
        signal("STOP", asha);                              // frozen between two lines of her program
        Thread.sleep(500);
        System.out.println("   Asha is frozen, and her lock has run out: " + (db.get("lock") == null));
        Process bilal = start("Bilal", checked);
        BufferedReader bilalSays = bilal.inputReader();
        System.out.println("   Bilal gets the lock, token " + bilalSays.readLine());
        System.out.println("   Bilal's write: " + bilalSays.readLine());
        signal("CONT", asha);
        System.out.println("   Asha wakes up, her write: " + ashaSays.readLine());
        asha.waitFor();
        bilal.waitFor();
        System.out.println("   the file says: " + db.hget("file", "text"));
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        db = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
        if (args.length == 2) {
            worker(args[0], Boolean.parseBoolean(args[1]));
        } else {
            System.out.println("storage that takes everything");
            story(false);
            System.out.println("storage that remembers the highest token");
            story(true);
        }
        db.close();
    }
}
