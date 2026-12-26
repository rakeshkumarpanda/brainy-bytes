# 2.7 Search and typeahead
# Example "invert" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Build an inverted index from five tiny pages, then answer a question with two words.
import re

pages = {1: "The red teapot", 2: "Teapots and cups", 3: "A red scarf, very red",
         4: "Cup with a red lid", 5: "Two small red teapots"}
STOP = {"the", "and", "a", "with"}

def words(text):
    found = re.findall(r"[a-z]+", text.lower())           # small letters, no commas
    return [w.removesuffix("s") for w in found if w not in STOP]

index = {}
for number, text in pages.items():
    for word in sorted(set(words(text))):
        index.setdefault(word, []).append(number)         # pages come in order, so every list is sorted

for word in sorted(index):
    print(f"{word:7s}", index[word])

def both(a, b):
    i = j = steps = 0
    found = []
    while i < len(a) and j < len(b):
        steps += 1
        if a[i] == b[j]:
            found.append(a[i]); i += 1; j += 1
        elif a[i] < b[j]:
            i += 1                                        # the smaller number cannot be in the other list
        else:
            j += 1
    return found, steps

first, second = words("Red Teapots")
print("question:", first, "+", second, "-> pages, steps:", *both(index[first], index[second]))
