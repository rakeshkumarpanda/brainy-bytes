// 7.6 Containers and Kubernetes from zero
// Program "box" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java box.java (Java 21 or newer).

// A container without Docker: one ordinary program, started behind walls that Linux itself offers.
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public class Main {
    static String read(String path) throws IOException {
        return Files.readString(Path.of(path)).strip();
    }

    static String hostname() throws IOException {
        return read("/proc/sys/kernel/hostname");
    }

    static List<String> names(String folder) throws IOException {
        try (var paths = Files.list(Path.of(folder))) {
            return paths.map(p -> p.getFileName().toString()).sorted().toList();
        }
    }

    static void look() throws IOException {
        var programs = new ArrayList<String>();
        for (String name : names("/proc")) {
            if (name.matches("\\d+")) programs.add(read("/proc/" + name + "/comm"));
        }
        System.out.println("   my name for this machine: " + hostname());
        System.out.println("   my process number: " + ProcessHandle.current().pid()
                + "  programs I can see: " + (programs.size() > 9 ? programs.size() : programs));
        System.out.println("   network cards: " + names("/sys/class/net"));
    }

    static void start(String title, String... walls) throws IOException, InterruptedException {
        System.out.println(title);
        var command = new ArrayList<>(List.of(walls));
        command.add(ProcessHandle.current().info().command().orElse("java"));
        command.addAll(List.of("-cp", Path.of(System.getProperty("java.class.path")).toAbsolutePath().toString(), "Main", "look"));
        var process = new ProcessBuilder(command).redirectErrorStream(true).start();
        String said = new String(process.getInputStream().readAllBytes());
        process.waitFor();
        System.out.print(said.replace(hostname(), "(the real name)"));
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length > 0) {
            look();
            return;
        }
        start("without walls");
        String[] walls = {"unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net",
                "sh", "-c", "mount -t sysfs none /sys; hostname tea-shop; exec \"$@\"", "sh"};
        start("behind walls", walls);
        System.out.println("outside, afterwards");
        System.out.println("   the name of the machine is unchanged: " + !hostname().equals("tea-shop"));
    }
}
