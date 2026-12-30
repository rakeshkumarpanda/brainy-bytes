// 8.14 The low level design round
// Program "dead" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java dead.java (Java 21 or newer).

// Two employees move money between two boxes in opposite directions. Each needs both boxes at the same time.
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.locks.ReentrantLock;

public class Main {
    static class Box {
        final String name;
        final ReentrantLock lock = new ReentrantLock();
        int cents;

        Box(String name, int cents) {
            this.name = name;
            this.cents = cents;
        }
    }

    static void move(Box a, Box b, int cents, boolean inOrder, List<String> answers) {
        boolean turn = inOrder && b.name.compareTo(a.name) < 0;
        Box first = turn ? b : a, second = turn ? a : b;
        first.lock.lock();
        try {
            Thread.sleep(50);                                     // enough time for the other one to take his first box
            if (!second.lock.tryLock(500, TimeUnit.MILLISECONDS)) {
                answers.add("gave up");
                return;
            }
            try {
                a.cents -= cents;
                b.cents += cents;
                answers.add("done");
            } finally {
                second.lock.unlock();
            }
        } catch (InterruptedException e) {
            answers.add("gave up");
        } finally {
            first.lock.unlock();
        }
    }

    public static void main(String[] args) throws InterruptedException {
        for (boolean inOrder : new boolean[] {false, true}) {
            Box north = new Box("north", 1000), south = new Box("south", 1000);
            List<String> answers = Collections.synchronizedList(new ArrayList<>());
            var jobs = List.of(new Thread(() -> move(north, south, 300, inOrder, answers)),
                    new Thread(() -> move(south, north, 100, inOrder, answers)));
            for (Thread job : jobs) job.start();
            for (Thread job : jobs) job.join();
            System.out.println((inOrder ? "always north first: " : "each his own order:  ")
                    + (answers.contains("gave up") ? "at least one gave up" : "both done")
                    + (inOrder ? " north " + north.cents + " south " + south.cents : ""));
        }
    }
}
