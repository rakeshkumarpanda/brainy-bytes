//@note The strange programs are methods of this class, and each one runs in a new process that is this class started again with a name. A real judge would first compile the text that a stranger has sent. Java cannot set limits for a new process, so a tiny shell sets them with ulimit and then turns itself into the strange program with exec. The virtual machine reserves many addresses at its start, so the memory is limited with its own option -Xmx.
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
    //@ One second of work, three seconds on the clock.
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

    //@ Set in the new process, so the limits hold for the stranger and not for us. A file may have 200 blocks of 512 bytes.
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
            //@ The clock on the wall is watched from outside.
            if (!p.waitFor(WALL, TimeUnit.SECONDS)) {
                p.destroyForcibly().waitFor();
                return "time on the clock is over";
            }
            if (Files.size(out) >= OUTPUT) return "too much output";     // first, because an endless talker also works too long
            //@ The system ended the process because the work took too long. Java reports 128 plus the number of the signal.
            if (p.exitValue() == 128 + 9 || p.exitValue() == 128 + 24) return "time of the processor is over";
            if (Files.readString(errors).contains("OutOfMemoryError")) return "memory is over";
            if (p.exitValue() != 0) return "stopped with an error";
            //@ Compare only after all limits are checked.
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
