# 2.7 Search and typeahead
# Example "segments" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A tiny index made of segments that never change. New pages wait in a buffer until a refresh.
class Index:
    def __init__(self):
        self.buffer, self.segments, self.deleted = {}, [], set()
        self.next = 0

    def add(self, text):
        self.buffer[self.next] = text.split()
        self.next += 1
        return self.next - 1

    def delete(self, page):
        self.buffer.pop(page, None)
        self.deleted.add(page)                       # the segments stay as they are

    def refresh(self):
        if self.buffer:
            lists = {}
            for page, text in self.buffer.items():
                for word in set(text):
                    lists.setdefault(word, []).append(page)
            self.segments.append(lists)              # written once, never changed again
            self.buffer = {}

    def merge(self):
        together = {}
        for lists in self.segments:                  # old to new, so the lists stay sorted
            for word, pages in lists.items():
                alive = [p for p in pages if p not in self.deleted]
                together[word] = together.get(word, []) + alive
        self.segments, self.deleted = [together], set()

    def search(self, word):
        found = [p for lists in self.segments for p in lists.get(word, [])]
        return [p for p in found if p not in self.deleted]

index = Index()
def show(what):
    size = sum(len(p) for lists in index.segments for p in lists.values())
    print(f"{what:26s} teapot: {str(index.search('teapot')):13s} segments {len(index.segments)}, entries {size}, deleted {len(index.deleted)}")

index.add("red teapot")
show("added a page")
index.refresh()
show("refresh")
for text in ("blue teapot", "blue cup"):
    index.add(text)
index.refresh()
show("two more and a refresh")
index.delete(0)
index.add("green teapot")                            # a change is a delete and an add
index.refresh()
show("page 0 became page 3")
index.merge()
show("merge")
