//== starter
record Call(String key, int amount, int now) {}

static class Bank {
    int balance;
    final int keep;

    Bank(int balance, int keep) {
        this.balance = balance;
        this.keep = keep;
    }

    // Returns the new balance as a text, or "key reused" or "refused".
    String pay(String key, int amount, int now) {
        // your code here
        return "" + balance;
    }
}

static List<String> play(int balance, int keep, Call... calls) {
    Bank bank = new Bank(balance, keep);
    List<String> answers = new ArrayList<>();
    for (Call c : calls) answers.add(bank.pay(c.key(), c.amount(), c.now()));
    return answers;
}
//== solution
record Call(String key, int amount, int now) {}

static class Bank {
    record Done(int at, int amount, int answer) {}

    int balance;
    final int keep;
    final Map<String, Done> done = new HashMap<>();

    Bank(int balance, int keep) {
        this.balance = balance;
        this.keep = keep;
    }

    // Returns the new balance as a text, or "key reused" or "refused".
    String pay(String key, int amount, int now) {
        Done old = done.get(key);
        if (old != null && now - old.at() <= keep) {
            return amount == old.amount() ? "" + old.answer() : "key reused";
        }
        if (amount > balance) return "refused";
        balance -= amount;
        done.put(key, new Done(now, amount, balance));
        return "" + balance;
    }
}

static List<String> play(int balance, int keep, Call... calls) {
    Bank bank = new Bank(balance, keep);
    List<String> answers = new ArrayList<>();
    for (Call c : calls) answers.add(bank.pay(c.key(), c.amount(), c.now()));
    return answers;
}
//== tests
play(1000, 60, new Call("a", 100, 0), new Call("a", 100, 5), new Call("b", 100, 6))
play(1000, 60, new Call("a", 100, 0), new Call("b", 50, 1), new Call("a", 100, 2))
play(1000, 60, new Call("a", 100, 0), new Call("a", 200, 5))
play(50, 60, new Call("a", 100, 0), new Call("a", 40, 1), new Call("a", 40, 2))
play(1000, 60, new Call("a", 100, 0), new Call("a", 100, 60), new Call("a", 100, 61))
