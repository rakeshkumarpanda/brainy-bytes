//@varies The random numbers of Java are others than those of Python, so two numbers of the middle column differ a little and the conclusion is the same.
// 100 edge cities, one origin. A page lives 60 seconds at the edge. How often is the origin asked?
import java.util.Arrays;
import java.util.Random;

public class Main {
    static final int CITIES = 100, LIFE = 60, HOUR = 3600;
    static final Random RANDOM = new Random(9);

    record Result(double hitRate, int origin) {}

    static Result oneHour(int readersPerSecond, boolean shield) {
        int[] edge = new int[CITIES];
        //@ For each city the second at which it got its copy.
        Arrays.fill(edge, -LIFE);
        int middle = -LIFE;                              // when the shield got its copy
        int origin = 0, edgeHits = 0, reads = 0;
        for (int second = 0; second < HOUR; second++) {
            for (int reader = 0; reader < readersPerSecond; reader++) {
                reads++;
                int city = RANDOM.nextInt(CITIES);
                //@ A fresh copy in this city.
                if (second - edge[city] < LIFE) {
                    edgeHits++;
                    continue;
                }
                if (shield && second - middle < LIFE) {
                    //@ The shield has a fresh copy and fills the city.
                    edge[city] = second;                 // the origin sleeps
                    continue;
                }
                //@ Only here the origin has to work.
                origin++;
                middle = edge[city] = second;
            }
        }
        return new Result((double) edgeHits / reads, origin);
    }

    public static void main(String[] args) {
        System.out.println("readers/s   edge hit rate   origin without shield   origin with shield");
        for (int rate : new int[] {1, 10, 100}) {
            Result alone = oneHour(rate, false), behind = oneHour(rate, true);
            System.out.printf("%9d   %11.0f%%   %,21d   %18d%n", rate, alone.hitRate() * 100, alone.origin(), behind.origin());
        }
    }
}
