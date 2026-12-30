// 1.1 What happens when you open a link
// Program "pool" in Java, from the Brainy Bytes System Design subject.
// Run it with java pool.java (Java 21 or newer).

// A web server with a fixed pool of workers. Each request needs one worker for some milliseconds.
// Requests that find every worker busy wait in the backlog.
import java.util.Arrays;

public class Main {
    public static void main(String[] args) {
        int workers = 2;
        int[] arrivals = {0, 0, 10, 20, 20, 30};     // ms when each request arrives
        int service = 50;                            // ms each request holds a worker

        int[] freeAt = new int[workers];             // when each worker is next free
        for (int i = 0; i < arrivals.length; i++) {
            int t = arrivals[i];
            int w = 0;                               // the worker who is free first
            for (int k = 1; k < workers; k++) {
                if (freeAt[k] < freeAt[w]) w = k;
            }
            int start = Math.max(t, freeAt[w]);
            freeAt[w] = start + service;
            int wait = start - t;
            System.out.printf("request %d: arrives %3d ms, worker %d, waits %3d ms, done at %3d ms%n",
                    i + 1, t, w + 1, wait, freeAt[w]);
        }
        System.out.println("last answer at " + Arrays.stream(freeAt).max().getAsInt() + " ms");
    }
}
