# 9.1 What is new in Python: from 3.12 to 3.15
# Example "wn_312" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from itertools import batched, pairwise

songs = ["Intro", "Rain", "Hills", "Night", "Home"]
print(list(batched(songs, 2)))                 # 3.12: groups of n (the last may be shorter)
print(list(pairwise([10, 13, 19])))            # 3.10: neighbours side by side

scores = {"asha": 91, "ben": 78}
print(f"{"top: " + max(scores, key=scores.get)}")      # 3.12: quotes can be reused inside f-strings
print(f"{'\n'.join(sorted(scores))}")                  # 3.12: backslashes inside {} are allowed


type Point = tuple[float, float]               # 3.12: the type statement


def middle[T](items: list[T]) -> T:            # 3.12: type parameters
    return items[len(items) // 2]


print(middle(songs), Point.__value__)
