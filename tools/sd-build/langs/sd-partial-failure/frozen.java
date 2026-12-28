//@note The program starts itself once more as a child process, and the two talk over the standard input and output of the child. Java can only end another process, so the command kill sends the signals. System.nanoTime of two JVMs cannot be compared, so both use the time of day.
// A program checks that it may work, is frozen by the operating system, and then works on without noticing.
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Scanner;

public class Main {
    static double clock() {
        return System.currentTimeMillis() / 1000.0;
    }

    // May work until a moment on the shared clock. Checks first, then writes.
    static void worker(double until, boolean careful) {
        //@ The check. This clock counts on during a freeze.
        if (clock() < until) {
            System.out.println("checked");
            double a = clock();
            //@ Stands for preparing the data. It keeps the processor busy for 0.3 seconds.
            while (clock() - a < 0.3) Thread.onSpinWait();    // prepares the write. The freeze happens in here
            double now = clock();
            //@ The second look, for the careful version only.
            if (careful && now >= until) {
                System.out.printf(Locale.ROOT, "checked once more, %.1f s too late, and did not write%n", now - until);
            } else if (now > until) {
                System.out.printf(Locale.ROOT, "wrote %.1f s after its right had ended%n", now - until);
            } else {
                System.out.println("wrote in time");
            }
        }
    }

    static void signal(String name, Process child) throws IOException, InterruptedException {
        new ProcessBuilder("kill", "-" + name, Long.toString(child.pid())).inheritIO().start().waitFor();
    }

    static String trial(int freeze, boolean careful) throws IOException, InterruptedException {
        var self = ProcessHandle.current().info();            // how this program itself was started
        List<String> command = new ArrayList<>(List.of(self.command().orElseThrow()));
        command.addAll(List.of(self.arguments().orElseThrow()));
        command.add("worker");
        Process child = new ProcessBuilder(command).start();
        try (var line = child.inputReader(); var tasks = child.outputWriter()) {
            line.readLine();                                  // it has started
            tasks.write((clock() + 1.0) + "\n" + careful + "\n");  // the right lasts one second
            tasks.flush();
            line.readLine();                                  // it has checked
            if (freeze > 0) {
                //@ From here on, not a single instruction of the child is carried out.
                signal("STOP", child);                        // as a full garbage collection or a paused VM would do
                Thread.sleep(1000L * freeze);
                //@ It goes on in the middle of the line where it stood.
                signal("CONT", child);
            }
            return line.readLine();
        }
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length > 0) {
            System.out.println("started");
            var tasks = new Scanner(System.in);
            worker(Double.parseDouble(tasks.nextLine()), Boolean.parseBoolean(tasks.nextLine()));
            return;
        }
        System.out.println("not frozen:              " + trial(0, false));
        System.out.println("frozen for 2 s:          " + trial(2, false));
        System.out.println("frozen, checks again:    " + trial(2, true));
    }
}
