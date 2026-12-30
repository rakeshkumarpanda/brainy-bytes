// 8.5 Design nearby search and ride hailing
// Assignment: The cells that a circle may touch. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-cells.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Cell(int i, int j) {
    @Override public String toString() { return "(" + i + ", " + j + ")"; }
}

static List<Cell> cells(int x, int y, int r, int size) {
    int left = Math.max(0, x - r) / size, right = (x + r) / size;
    int low = Math.max(0, y - r) / size, high = (y + r) / size;
    List<Cell> out = new ArrayList<>();
    for (int i = left; i <= right; i++) {
        for (int j = low; j <= high; j++) out.add(new Cell(i, j));
    }
    return out;
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("cells(49, 45, 15, 25)", "[(1, 1), (1, 2), (2, 1), (2, 2)]", () -> cells(49, 45, 15, 25));
        check("cells(12, 12, 5, 25)", "[(0, 0)]", () -> cells(12, 12, 5, 25));
        check("cells(49, 45, 25, 10).size()", "36", () -> cells(49, 45, 25, 10).size());
        check("cells(2, 2, 5, 25)", "[(0, 0)]", () -> cells(2, 2, 5, 25));
    }
}
