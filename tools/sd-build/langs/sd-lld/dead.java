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
        //@ With the rule, both begin with the box whose name comes first.
        boolean turn = inOrder && b.name.compareTo(a.name) < 0;
        Box first = turn ? b : a, second = turn ? a : b;
        first.lock.lock();
        try {
            //@ A short pause, so that the other one can take his first box.
            Thread.sleep(50);                                     // enough time for the other one to take his first box
            //@ A lock with a time limit. Without it the program would stand here for ever.
            if (!second.lock.tryLock(500, TimeUnit.MILLISECONDS)) {
                answers.add("gave up");
                return;
            }
            try {
                //@ Both numbers change while both locks are held.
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
