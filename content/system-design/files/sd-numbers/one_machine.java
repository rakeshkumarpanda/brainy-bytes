// 1.3 Latency numbers, percentiles and estimation
// Program "one_machine" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java one_machine.java (Java 21 or newer).

// How many small operations per second can one machine do? Two standard tools, one Postgres and one Redis.
// Everything runs on this one computer: the tools and the servers share its processor cores.
import java.io.IOException;
import java.net.URI;
import java.util.regex.Pattern;

public class Main {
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
        out(PGBENCH + " -i -q -s 10");
        for (int clients : new int[] {1, 8, 32}) {
            String text = out(PGBENCH + " -S -M prepared -c " + clients + " -j 2 -T 5");
            System.out.printf("Postgres, %2d clients %,9d indexed reads a second, %.2f ms each%n",
                    clients, hundreds(find(text, "tps")), find(text, "latency average"));
        }
        for (int clients : new int[] {1, 50}) {
            String text = out("redis-benchmark -p " + REDIS_PORT + " -t get -n 200000 -c " + clients + " --csv");
            String rate = text.strip().lines().toList().getLast().split(",")[1].replace("\"", "");
            System.out.printf("Redis,    %2d clients %,9d reads a second%n", clients, hundreds(Double.parseDouble(rate)));
        }
    }
}
