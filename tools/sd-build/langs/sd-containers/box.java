//@note The program inside is this same class, started again with the word look. The walls come from the command unshare, as in Python. Java has no simple call for the name of the machine, so we read it from /proc.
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

    //@ The program inside. It only asks and prints.
    static void look() throws IOException {
        var programs = new ArrayList<String>();
        for (String name : names("/proc")) {
            //@ In Linux every process has a folder in /proc, so this lists all that can be seen.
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
        //@ We hide the real name of the build machine in the output.
        System.out.print(said.replace(hostname(), "(the real name)"));
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length > 0) {
            look();
            return;
        }
        start("without walls");
        //@ New namespaces for the name, the process numbers, the files and the network.
        String[] walls = {"unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net",
                //@ Inside we show the new network, give the box a name and then become the real program.
                "sh", "-c", "mount -t sysfs none /sys; hostname tea-shop; exec \"$@\"", "sh"};
        start("behind walls", walls);
        System.out.println("outside, afterwards");
        //@ Outside, nothing has been renamed.
        System.out.println("   the name of the machine is unchanged: " + !hostname().equals("tea-shop"));
    }
}
