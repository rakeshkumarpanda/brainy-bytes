//== starter
record Event(int minute, String kind, String who) {}

static List<Boolean> seats(int length, Event... events) {
    // your code here
    return List.of();
}
//== solution
record Event(int minute, String kind, String who) {}

static List<Boolean> seats(int length, Event... events) {
    String state = "free", holder = "";
    int until = 0;
    List<Boolean> answers = new ArrayList<>();
    for (Event e : events) {
        boolean ok = false;
        if (e.kind().equals("hold") && (state.equals("free") || (state.equals("held") && e.minute() >= until))) {
            state = "held";
            holder = e.who();
            until = e.minute() + length;
            ok = true;
        } else if (e.kind().equals("pay") && state.equals("held") && holder.equals(e.who()) && e.minute() < until) {
            state = "sold";
            ok = true;
        }
        answers.add(ok);
    }
    return answers;
}
//== tests
seats(10, new Event(0, "hold", "A"), new Event(5, "hold", "B"), new Event(8, "pay", "A"), new Event(20, "hold", "B"))
seats(10, new Event(0, "hold", "A"), new Event(10, "hold", "B"), new Event(12, "pay", "A"), new Event(13, "pay", "B"))
seats(10, new Event(0, "hold", "A"), new Event(12, "pay", "A"))
seats(10)
