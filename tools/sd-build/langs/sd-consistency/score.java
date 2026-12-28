//@note A record holds one score. Two records with the same numbers are equal, as two tuples are in Python, so history.contains works without extra code.
// The score of one football match, written goal by goal. Which answers may a reader get, and from which guarantee?
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

public class Main {
    record Score(int home, int away) {
        @Override
        public String toString() {
            return home + ":" + away;
        }
    }

    static String join(List<Score> scores, String between) {
        return scores.stream().map(Score::toString).collect(Collectors.joining(between));
    }

    public static void main(String[] args) {
        List<String> goals = List.of("home", "away", "home", "home", "away");
        List<Score> history = new ArrayList<>(List.of(new Score(0, 0)));
        for (String team : goals) {
            Score last = history.getLast();
            history.add(team.equals("home") ? new Score(last.home() + 1, last.away()) : new Score(last.home(), last.away() + 1));
        }
        System.out.println("the true history: " + join(history, "  "));

        int now = history.size() - 1;
        int seen = 4;                                  // this reader has already seen the state after goal 4
        List<Score> anyMix = new ArrayList<>();
        //@ Every number of the home team can meet every number of the away team.
        for (int home = 0; home <= history.getLast().home(); home++) {
            for (int away = 0; away <= history.getLast().away(); away++) anyMix.add(new Score(home, away));
        }

        Map<String, List<Score>> allowed = new LinkedHashMap<>();
        allowed.put("strong", List.of(history.get(now)));
        allowed.put("at most 2 behind", history.subList(now - 2, now + 1));
        allowed.put("monotonic", history.subList(seen, now + 1));
        allowed.put("prefix", history);
        allowed.put("eventual", anyMix);
        allowed.forEach((name, scores) ->
                System.out.printf("%-17s %2d possible: %s%n", name, scores.size(), join(scores, " ")));
        List<Score> never = anyMix.stream().filter(s -> !history.contains(s)).toList();
        System.out.println("scores that never existed: " + join(never, " "));
    }
}
