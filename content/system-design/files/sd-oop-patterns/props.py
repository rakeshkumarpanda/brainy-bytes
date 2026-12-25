# 8.13 Object oriented design and patterns
# Example "props" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A list that counts how many dishes were ever added. First by inheritance, then by composition.
class CountingList(list):
    def __init__(self):
        super().__init__()
        self.added = 0

    def append(self, dish):
        self.added += 1
        super().append(dish)


class Menu:
    def __init__(self):
        self._dishes = []
        self.added = 0

    def add(self, dish):
        self.added += 1
        self._dishes.append(dish)

    def add_all(self, dishes):
        for dish in dishes:
            self.add(dish)

    def __len__(self):
        return len(self._dishes)


a = CountingList()
a.append("soup")
a.extend(["rice", "fish"])
a += ["cake"]
print("inheritance: holds", len(a), "and counted", a.added)

b = Menu()
b.add("soup")
b.add_all(["rice", "fish", "cake"])
print("composition: holds", len(b), "and counted", b.added)
print("can somebody clear it:", hasattr(a, "clear"), hasattr(b, "clear"))
