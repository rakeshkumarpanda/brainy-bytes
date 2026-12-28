// 7.8 Security and privacy architecture
// Program "dates" in Java, from the Brainy Bytes System Design subject.
// Run it with java dates.java (Java 21 or newer).

// Two calendars: which part of India's data law is in force on a day, and when a report after a leak is due.
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Locale;
import java.util.stream.Collectors;

public class Main {
    record Phase(LocalDate start, String text) {}

    static final List<Phase> PHASES = List.of(
            new Phase(LocalDate.of(2026, 11, 13), "consent managers can register"),
            new Phase(LocalDate.of(2027, 5, 13), "duties of companies and rights of people"));

    public static void main(String[] args) {
        for (var today : List.of(LocalDate.of(2026, 10, 1), LocalDate.of(2026, 12, 25), LocalDate.of(2027, 6, 1))) {
            String active = PHASES.stream().filter(p -> !p.start().isAfter(today)).map(Phase::text)
                    .collect(Collectors.joining("; "));
            long waiting = PHASES.stream().filter(p -> p.start().isAfter(today))
                    .mapToLong(p -> ChronoUnit.DAYS.between(today, p.start())).findFirst().orElse(0);
            System.out.println(today + " | in force: " + (active.isEmpty() ? "only the first part" : active)
                    + " | next part in " + waiting + " days");
        }

        var known = LocalDateTime.of(2027, 6, 4, 18, 30);                // a Friday evening
        var due = known.plusHours(72);
        var weekdayAndTime = DateTimeFormatter.ofPattern("EEEE HH:mm", Locale.ENGLISH);
        System.out.println("leak known: " + known.format(weekdayAndTime) + " | detailed report due: " + due.format(weekdayAndTime));
        var asked = LocalDate.of(2027, 6, 4);
        System.out.println("a request of a person, answered within 90 days: until " + asked.plusDays(90));
    }
}
