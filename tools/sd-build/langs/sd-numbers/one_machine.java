//@note The work is done by two tools, pgbench and redis-benchmark. The program only starts them with a ProcessBuilder and reads their text, so the language makes no difference to the numbers.
//@varies The numbers depend on the processor and on what else runs on it.
// How many small operations per second can one machine do? Two standard tools, one Postgres and one Redis.
// Everything runs on this one computer: the tools and the servers share its processor cores.
import java.io.IOException;
import java.net.URI;
import java.util.regex.Pattern;

public class Main {
    //@ pgbench comes with Postgres. Set PGBENCH if it lives in another place on your computer.
    static final String PGBENCH = System.getenv().getOrDefault("PGBENCH", "/usr/lib/postgresql/16/bin/pgbench");
    static final int REDIS_PORT = URI.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0")).getPort();

    static String out(String command) throws IOException, InterruptedException {
        var process = new ProcessBuilder(command.split(" ")).redirectError(ProcessBuilder.Redirect.DISCARD).start();
        String text = new String(process.getInputStream().readAllBytes());
        if (process.waitFor() != 0) throw new IOException("this command failed: " + command);
        return text;
    }

    static double find(String text, String name) {
        return Pattern.compile(name + " = ([\\d.]+)").matcher(text).results()
                .mapToDouble(found -> Double.parseDouble(found.group(1))).findFirst().orElseThrow();
    }

    static long hundreds(double n) {
        return Math.round(n / 100) * 100;                   // the last digits are noise, so round to hundreds
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        System.out.println("processor cores on this machine: " + Runtime.getRuntime().availableProcessors());
        //@ Fill a table with 1,000,000 rows. All of it fits in memory.
        out(PGBENCH + " -i -q -s 10");
        for (int clients : new int[] {1, 8, 32}) {
            //@ -S means only reads, one row by its key. -c is how many clients ask at the same time, -T is the length in seconds.
            String text = out(PGBENCH + " -S -M prepared -c " + clients + " -j 2 -T 5");
            System.out.printf("Postgres, %2d clients %,9d indexed reads a second, %.2f ms each%n",
                    clients, hundreds(find(text, "tps")), find(text, "latency average"));
        }
        for (int clients : new int[] {1, 50}) {
            //@ redis-benchmark comes with Redis and sends small GET requests.
            String text = out("redis-benchmark -p " + REDIS_PORT + " -t get -n 200000 -c " + clients + " --csv");
            String rate = text.strip().lines().toList().getLast().split(",")[1].replace("\"", "");
            System.out.printf("Redis,    %2d clients %,9d reads a second%n", clients, hundreds(Double.parseDouble(rate)));
        }
    }
}
