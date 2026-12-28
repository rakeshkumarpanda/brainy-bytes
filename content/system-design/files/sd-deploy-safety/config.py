# 7.3 Changing code and settings safely
# Example "config" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One settings file, four ways to receive it. The program has room for 200 rules, as in a real case of 2025.
ROOM = 200


def parse(text):
    """the code that really uses the file. It gives up when the rules do not fit"""
    rules = [line for line in text.split() if line]
    if not rules:
        raise ValueError("no rules at all")
    if len(rules) > ROOM:
        raise ValueError(f"{len(rules)} rules, room for {ROOM}")
    return rules


def other_check(text):
    """a second description of the same file, written by another team"""
    return len(text.split()) <= 1000


class Server:
    def __init__(self, keep_last):
        self.keep_last, self.rules, self.alive, self.alarm = keep_last, ["r1"], True, ""

    def receive(self, text):
        try:
            self.rules = parse(text)
        except ValueError as e:
            self.alarm = str(e)
            self.alive = self.keep_last                     # without a last good copy the program dies


def publish(text, fleet, gate, steps):
    if gate and not gate(text):
        return "refused at the gate"
    done = 0
    for size in steps:
        for server in fleet[done:size]:
            server.receive(text)
        done = size
        if any(s.alarm for s in fleet[:done]):
            return f"stopped after {done}"
    return "sent to all"


def real_check(text):                                       # the gate runs the very code that will read the file
    try:
        return bool(parse(text))
    except ValueError:
        return False


good = " ".join(f"r{i}" for i in range(120))
double = good + " " + good                                  # each rule twice, because a query changed
ways = [("no protection       ", False, None, [100]), ("other team's check  ", False, other_check, [100]),
        ("keep the last good  ", True, None, [100]), ("steps of 1, 10, 100 ", True, None, [1, 10, 100]),
        ("check with real code", True, real_check, [1, 10, 100])]
for name, keep, gate, steps in ways:
    fleet = [Server(keep) for _ in range(100)]
    publish(good, fleet, gate, steps)
    what = publish(double, fleet, gate, steps)
    alive, alarms = sum(s.alive for s in fleet), sum(bool(s.alarm) for s in fleet)
    print(f"{name}: {what:20s} alive {alive:3d}, saw the bad file {alarms:3d}")
