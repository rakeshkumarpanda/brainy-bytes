// 3.2 Choosing a data model
// Program "questions" in Java, from the Brainy Bytes System Design subject.
// Run it with java questions.java (Java 21 or newer).

// The questions of one product with their rates. Which ones does each model answer with a single lookup?
import java.util.List;

public class Main {
    record Question(String name, int perSecond, List<String> answeredBy) {}

    public static void main(String[] args) {
        List<Question> questions = List.of(
                new Question("open one profile by its id", 4_000, List.of("document", "key value", "tables")),
                new Question("log in: find a person by email", 300, List.of("tables")),
                new Question("change the name of a company", 1, List.of("tables")),
                new Question("all people of one company", 50, List.of("tables")),
                new Question("friends of the friends of a person", 20, List.of("graph")));

        int total = 0;
        for (Question q : questions) total += q.perSecond();
        for (String model : List.of("key value", "document", "tables", "graph")) {
            int good = 0, rate = 0;
            for (Question q : questions) {
                if (q.answeredBy().contains(model)) {
                    good++;
                    rate += q.perSecond();
                }
            }
            System.out.printf("%-10s answers %d of %d questions directly, %.1f%% of the traffic%n",
                    model, good, questions.size(), 100.0 * rate / total);
        }
    }
}
