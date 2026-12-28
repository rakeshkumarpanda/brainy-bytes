# 2.7 Search and typeahead
# Example "trie" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A trie for suggestions. Every node keeps the best three completions below it.
class Node:
    def __init__(self):
        self.next, self.best = {}, []

root, nodes = Node(), 1

def add(word, count):
    global nodes
    node = root
    for letter in word:
        if letter not in node.next:
            node.next[letter] = Node()
            nodes += 1
        node = node.next[letter]
        node.best = sorted(node.best + [(-count, word)])[:3]      # most wanted first, then by name

def suggest(prefix):
    node = root
    for letter in prefix:
        node = node.next.get(letter)
        if node is None:
            return []
    return [word for _, word in node.best]

for word, count in [("tea", 90), ("teapot", 60), ("teacher", 80), ("team", 95), ("ten", 40), ("toy", 70)]:
    add(word, count)
print("letters in all words:", sum(len(w) for w in ("tea", "teapot", "teacher", "team", "ten", "toy")), " nodes:", nodes)
for prefix in ("t", "te", "tea", "teap", "x"):
    print(f"{prefix:5s}", suggest(prefix))
