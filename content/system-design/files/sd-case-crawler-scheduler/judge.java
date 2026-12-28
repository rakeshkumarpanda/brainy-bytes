// 8.9 Design a web crawler and a job scheduler
// Program "judge" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java judge.java (Java 21 or newer).

// A tiny judge: run small programs of strangers with limits and compare their output. Linux or macOS, for learning only.
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Scanner;
import java.util.concurrent.TimeUnit;

public class Main {
    static final int CPU = 1, WALL = 3, OUTPUT = 100 * 1024;         // seconds of work, seconds on the clock, bytes
    static final String MEMORY = "-Xmx512m";

    static int number() {
        return new Scanner(System.in).nextInt();
    }

    static void sum() {
        int n = number();
        System.out.println(n * (n + 1) / 2);
    }

    static void wrongSum() {
        int n = number();
        System.out.println(n * n / 2);
    }

    static void sleep() {
        try {
            Thread.sleep(60_000);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    static void takeTwoGigabytes() {
        byte[] x = new byte[Integer.MAX_VALUE - 8];
        System.out.println(x.length);
    }

    static final Map<String, Runnable> SENT = new LinkedHashMap<>();
    static {
        SENT.put("right", Main::sum);
        SENT.put("wrong", Main::wrongSum);
        SENT.put("never ends", () -> { while (true) Thread.onSpinWait(); });
        SENT.put("sleeps", Main::sleep);
        SENT.put("too hungry", Main::takeTwoGigabytes);
        SENT.put("crashes", () -> Integer.parseInt("one"));
        SENT.put("talks too much", () -> { while (true) System.out.println("la".repeat(1000)); });
    }

    record Test(String given, String wanted) {}

    static final List<Test> TESTS = List.of(new Test("10", "55"), new Test("1", "1"));

    static final String LIMITS = "ulimit -t " + CPU + "; ulimit -f " + OUTPUT / 512 + "; exec \"$0\" \"$@\"";

    static String judge(String name) throws IOException, InterruptedException {
        String java = ProcessHandle.current().info().command().orElse("java");
        for (Test test : TESTS) {
            Path room = Files.createTempDirectory("judge"), out = room.resolve("out"), errors = room.resolve("errors");
            var builder = new ProcessBuilder("sh", "-c", LIMITS, java, MEMORY, "-cp", System.getProperty("java.class.path"), "Main", name)
                    .directory(room.toFile()).redirectOutput(out.toFile()).redirectError(errors.toFile());
            builder.environment().clear();
            Process p = builder.start();
            try (var input = p.outputWriter()) {
                input.write(test.given());
            }
            if (!p.waitFor(WALL, TimeUnit.SECONDS)) {
                p.destroyForcibly().waitFor();
                return "time on the clock is over";
            }
            if (Files.size(out) >= OUTPUT) return "too much output";     // first, because an endless talker also works too long
            if (p.exitValue() == 128 + 9 || p.exitValue() == 128 + 24) return "time of the processor is over";
            if (Files.readString(errors).contains("OutOfMemoryError")) return "memory is over";
            if (p.exitValue() != 0) return "stopped with an error";
            if (!Files.readString(out).strip().equals(test.wanted())) return "wrong answer for " + test.given();
        }
        return "accepted";
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length > 0) {
            SENT.get(args[0]).run();                                     // we are the strange program
            return;
        }
        long start = System.nanoTime();
        for (String name : SENT.keySet()) System.out.printf("%-15s %s%n", name, judge(name));
        System.out.println("the judge itself is still alive: " + (System.nanoTime() - start < 30_000_000_000L));
    }
}
