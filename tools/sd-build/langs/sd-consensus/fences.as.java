//== starter
static class Storage {
    String write(String file, int token, String text) {
        // your code here
        return "ok";
    }

    String read(String file, int token) {
        // your code here
        return null;
    }
}

/** One call. A read has no text. */
record Call(String name, String file, int token, String text) {}

static Call write(String file, int token, String text) {
    return new Call("write", file, token, text);
}

static Call read(String file, int token) {
    return new Call("read", file, token, null);
}

static List<String> play(Call... calls) {
    Storage s = new Storage();
    List<String> answers = new ArrayList<>();
    for (Call c : calls) {
        answers.add(c.name().equals("write") ? s.write(c.file(), c.token(), c.text()) : s.read(c.file(), c.token()));
    }
    return answers;
}
//== solution
static class Storage {
    private final Map<String, String> text = new HashMap<>();
    private final Map<String, Integer> highest = new HashMap<>();

    private boolean seen(String file, int token) {
        if (token < highest.getOrDefault(file, 0)) return false;
        highest.put(file, token);
        return true;
    }

    String write(String file, int token, String newText) {
        if (!seen(file, token)) return "too old";
        text.put(file, newText);
        return "ok";
    }

    String read(String file, int token) {
        return seen(file, token) ? text.get(file) : "too old";
    }
}

/** One call. A read has no text. */
record Call(String name, String file, int token, String text) {}

static Call write(String file, int token, String text) {
    return new Call("write", file, token, text);
}

static Call read(String file, int token) {
    return new Call("read", file, token, null);
}

static List<String> play(Call... calls) {
    Storage s = new Storage();
    List<String> answers = new ArrayList<>();
    for (Call c : calls) {
        answers.add(c.name().equals("write") ? s.write(c.file(), c.token(), c.text()) : s.read(c.file(), c.token()));
    }
    return answers;
}
//== tests
play(write("a", 33, "x"), write("a", 34, "y"), write("a", 33, "z"), read("a", 34))
play(write("a", 33, "x"), read("a", 34), write("a", 33, "late"))
play(write("a", 34, "x"), write("b", 33, "y"))
play(write("a", 34, "x"), write("a", 34, "y"), read("a", 33))
play(read("c", 5), write("c", 4, "x"), write("c", 5, "y"))
