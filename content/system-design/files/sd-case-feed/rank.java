// 8.2 News feed and notifications
// Program "rank" in Java, from the Brainy Bytes System Design subject.
// Run it with java rank.java (Java 21 or newer).

// From candidates to a page: a score for each post, and never two posts of one author in a row.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Collectors;

public class Main {
    record Post(String author, int hours, double closeness, int likes) {     // closeness goes from 0 to 1
        double score() {
            double interest = closeness + 0.1 * String.valueOf(likes).length();     // digits: 10 times the likes count only a little more
            return interest / Math.pow(hours + 2, 0.8);                             // an old post sinks
        }
    }

    static String authors(List<Post> posts) {
        return posts.stream().map(Post::author).collect(Collectors.joining(" "));
    }

    public static void main(String[] args) {
        List<Post> ranked = new ArrayList<>(List.of(
                new Post("asha", 1, 0.9, 12), new Post("asha", 2, 0.9, 40), new Post("asha", 3, 0.9, 5),
                new Post("star", 1, 0.2, 9000), new Post("star", 6, 0.2, 20000),
                new Post("carl", 20, 0.8, 3), new Post("dev", 4, 0.5, 30)));
        ranked.sort(Comparator.comparingDouble(Post::score).reversed());
        for (Post p : ranked) {
            System.out.printf("%.3f  %-4s %2d h old, %,d likes%n", p.score(), p.author(), p.hours(), p.likes());
        }

        List<Post> page = new ArrayList<>(), rest = new ArrayList<>(ranked);
        String last = "";
        while (!rest.isEmpty()) {
            Post pick = rest.get(0);                        // if only one author is left, take the best one
            for (Post p : rest) {
                if (!p.author().equals(last)) {
                    pick = p;
                    break;
                }
            }
            page.add(pick);
            rest.remove(pick);
            last = pick.author();
        }
        System.out.println("by score:     " + authors(ranked));
        System.out.println("on the page:  " + authors(page));
    }
}
