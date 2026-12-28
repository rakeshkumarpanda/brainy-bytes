//@note The two programs inside are this same class, started again with the word hungry or busy. Memory of the JVM itself counts against the limit as well. Java reports a process that was ended by a signal with the code 128 plus the number of the signal, and SIGKILL has the number 9.
// Two promises that the Linux kernel keeps for every container: how much memory, and how much processor time.
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class Main {
    static final Path ROOT = Path.of("/sys/fs/cgroup");
    //@ Newer systems have cgroup version 2 with other file names. The recording was made with version 1.
    static final boolean V2 = Files.exists(ROOT.resolve("cgroup.controllers"));     // newer systems have version 2, older ones version 1

    static void write(Path path, Object text) throws IOException {
        Files.writeString(path, text.toString());
    }

    static Path group(String kind, String name) throws IOException {
        //@ Version 2 must first be told which kinds of limits the groups below may use.
        if (V2) write(ROOT.resolve("cgroup.subtree_control"), "+" + kind);
        return Files.createDirectories(V2 ? ROOT.resolve(name) : ROOT.resolve(kind).resolve(name));
    }

    record Ending(int code, List<String> lines) {}

    static Ending runIn(Path path, String program) throws IOException, InterruptedException {
        String java = ProcessHandle.current().info().command().orElse("java");
        //@ The child waits for a line of input, so that it is in the group before it starts to work.
        var child = new ProcessBuilder(java, "-cp", System.getProperty("java.class.path"), "Main", program).start();
        write(path.resolve("cgroup.procs"), child.pid());
        try (var input = child.outputWriter()) {
            input.write("go\n");
        }
        var lines = child.inputReader().lines().toList();
        return new Ending(child.waitFor(), lines);
    }

    static void hungry() {
        var held = new ArrayList<byte[]>();
        for (int i = 1; i <= 20; i++) {
            var block = new byte[10_000_000];
            //@ The bytes are really written, so that they really occupy memory.
            Arrays.fill(block, (byte) 'x');                      // ten million bytes, really written
            held.add(block);
            System.out.println(held.size() * 10);
        }
    }

    static void busy() {
        long end = System.nanoTime() + 3_000_000_000L;
        while (System.nanoTime() < end) Thread.onSpinWait();
        //@ totalCpuDuration counts only the time in which the program really had a processor.
        var work = ProcessHandle.current().info().totalCpuDuration().orElseThrow();
        System.out.printf("%.1f%n", work.toMillis() / 1000.0);
    }

    static long pauses(Path cpu) throws IOException {
        for (String line : Files.readAllLines(cpu.resolve("cpu.stat"))) {
            if (line.startsWith("nr_throttled ")) return Long.parseLong(line.split(" ")[1]);
        }
        throw new IOException("no nr_throttled in cpu.stat");
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length > 0) {
            System.in.read();                                    // wait for the start signal
            if (args[0].equals("hungry")) hungry(); else busy();
            return;
        }
        Path mem = group("memory", "sd-memory");
        //@ The limit is one number in one file.
        write(mem.resolve(V2 ? "memory.max" : "memory.limit_in_bytes"), 100_000_000);
        var ending = runIn(mem, "hungry");
        System.out.println("memory limit 100 MB, the program wants 200 MB");
        System.out.println("   last size it reported: " + ending.lines().getLast() + " MB");
        System.out.println("   it ended with code: " + ending.code() + (ending.code() == 128 + 9 ? ", which means SIGKILL" : ""));

        Path cpu = group("cpu", "sd-cpu");
        //@ So many thousandths of a second of work in each tenth of a second.
        for (int share : new int[] {100, 50, 20}) {              // thousandths of a second in each tenth of a second
            if (V2) write(cpu.resolve("cpu.max"), share * 1000 + " 100000");
            else write(cpu.resolve("cpu.cfs_quota_us"), share * 1000);
            //@ The kernel counts how many periods ended with a forced pause.
            long before = pauses(cpu);
            String work = runIn(cpu, "busy").lines().getLast();
            boolean often = pauses(cpu) - before > 5;
            System.out.printf("limit %3d ms of every 100 ms: 3 seconds on the clock, about %s s of work, stopped %s%n",
                    share, work, often ? "often" : "hardly ever");
        }
        Files.delete(mem);
        Files.delete(cpu);
    }
}
