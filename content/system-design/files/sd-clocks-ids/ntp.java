// 4.2 Time, order and unique ids
// Program "ntp" in Java, from the Brainy Bytes System Design subject.
// Run it with java ntp.java (Java 21 or newer).

// How a computer asks for the time. The server is right, our clock is 300 ms behind.
public class Main {
    static final int OUR_ERROR = -300;

    // The four readings, and what the computer calculates from them. All in ms.
    record Reading(int t1, int t2, int t3, int t4) {
        int travel() {
            return (t4 - t1) - (t3 - t2);
        }

        double offset() {
            return ((t2 - t1) + (t3 - t4)) / 2.0;
        }
    }

    static Reading ask(int there, int inside, int back) {
        int trueTime = 10_000;                    // the true time when we ask
        int t1 = trueTime + OUR_ERROR;            // our clock, when the question leaves
        int t2 = trueTime + there;                // clock of the server, when it arrives
        int t3 = t2 + inside;                     // clock of the server, when the answer leaves
        int t4 = t3 + back + OUR_ERROR;           // our clock, when the answer arrives
        return new Reading(t1, t2, t3, t4);
    }

    public static void main(String[] args) {
        System.out.println("  there  back      t1     t2     t3     t4   travel   correction   still wrong by");
        for (int[] way : new int[][] {{20, 20}, {100, 100}, {20, 100}, {10, 210}}) {
            Reading r = ask(way[0], 5, way[1]);
            System.out.printf("%7d%6d%8d%7d%7d%7d%9d%13.0f%17.0f ms%n", way[0], way[1], r.t1(), r.t2(), r.t3(), r.t4(), r.travel(), r.offset(), 300 - r.offset());
        }

        System.out.println();
        for (int ppm : new int[] {20, 50, 200}) {
            System.out.printf("a clock that is %3d millionths too fast gains %7.1f ms a day, %4.1f ms in 30 seconds%n", ppm, ppm * 86400 / 1000.0, ppm * 30 / 1000.0);
        }
    }
}
