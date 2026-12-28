// Program "race" in Java, from the Brainy Bytes System Design subject.

import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.ReentrantLock;

public class race {
    static class Lot {
        private int free;
        private final ReentrantLock lock;

        Lot(int free, boolean guarded) { this.free = free; this.lock = guarded ? new ReentrantLock() : null; }

        boolean enter() throws InterruptedException {
            if (lock == null) return lookThenTake();
            lock.lock();                             // one at a time until unlock
            try {
                return lookThenTake();
            } finally {
                lock.unlock();                       // also when something goes wrong inside
            }
        }

        private boolean lookThenTake() throws InterruptedException {
            if (free <= 0) return false;
            Thread.sleep(50);                        // printing the ticket. The others are not waiting
            free--;
            return true;
        }
    }

    static int rush(Lot lot, int cars) throws Exception {
        try (ExecutorService pool = Executors.newFixedThreadPool(cars)) {
            List<Callable<Boolean>> jobs = new ArrayList<>();
            CountDownLatch gate = new CountDownLatch(cars);
            for (int i = 0; i < cars; i++) jobs.add(() -> { gate.countDown(); gate.await(); return lot.enter(); });
            int yes = 0;
            for (Future<Boolean> f : pool.invokeAll(jobs)) if (f.get()) yes++;
            return yes;
        }
    }

    public static void main(String[] args) throws Exception {
        for (boolean guarded : new boolean[] {false, true})
            System.out.println((guarded ? "with a lock: " : "without: ") + rush(new Lot(1, guarded), 8) + " of 8 cars got the last spot");
    }
}
