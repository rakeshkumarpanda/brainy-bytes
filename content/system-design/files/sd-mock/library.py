# 8.16 Mock interviews and the final exam
# Example "library" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The core of the library task: copies, loans and a fair line of waiting readers.
class Library:
    def __init__(self, copies, days=14, hold=3):
        self.free = dict(copies)                 # title -> copies on the shelf
        self.loans, self.lines, self.kept = {}, {}, {}
        self.days, self.hold = days, hold

    def borrow(self, who, title, today):
        self._expire(title, today)
        if (who, title) in self.loans or title not in self.free:
            return "no"
        if (title, who) in self.kept:            # a copy was laid aside for this reader
            del self.kept[title, who]
        elif self.free[title]:
            self.free[title] -= 1
        else:
            line = self.lines.setdefault(title, [])
            if who not in line:
                line.append(who)
            return f"place {line.index(who) + 1} in line"
        self.loans[who, title] = today + self.days
        return f"until day {today + self.days}"

    def give_back(self, who, title, today):
        if self.loans.pop((who, title), None) is None:
            return "no"
        self._pass_on(title, today)
        return "thanks"

    def _pass_on(self, title, today):            # the next in line, or the shelf
        if self.lines.get(title):
            self.kept[title, self.lines[title].pop(0)] = today + self.hold
        else:
            self.free[title] += 1

    def _expire(self, title, today):             # laid aside and not fetched in time
        for key in [k for k, last in self.kept.items() if k[0] == title and last < today]:
            del self.kept[key]
            self._pass_on(title, today)

    def copies(self, title):                     # always true: this number never changes
        return (self.free[title] + sum(t == title for _, t in self.loans) + sum(t == title for t, _ in self.kept))

lib = Library({"Momo": 1})
for act, who, day in [("borrow", "Ada", 1), ("borrow", "Ben", 2), ("borrow", "Cem", 3), ("give_back", "Ada", 9),
                      ("borrow", "Dia", 10), ("borrow", "Cem", 13), ("give_back", "Ben", 14), ("borrow", "Ben", 14)]:
    print(f"day {day:2d} {who} {act:9s} {getattr(lib, act)(who, 'Momo', day):16s} copies {lib.copies('Momo')}")
