# 2.7 Search and typeahead
# Example "shards" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One index cut into 5 shards. How much work is page 1 of the results, and how much is page 1,000?
import heapq
import random

random.seed(2)
shards = [sorted((round(random.random(), 6) for _ in range(20_000)), reverse=True) for _ in range(5)]   # scores

def page(number, size=10):
    need = number * size                                     # a shard cannot know which of its hits are too low
    sent = [hits[:need] for hits in shards]
    merged = heapq.nlargest(need, (score for part in sent for score in part))
    return merged[-size:], sum(len(part) for part in sent)

def after(score, size=10):
    sent = [[s for s in hits if s < score][:size] for hits in shards]    # a real shard jumps there
    return heapq.nlargest(size, (s for part in sent for s in part)), sum(len(part) for part in sent)

truth = sorted((s for hits in shards for s in hits), reverse=True)
for number in (1, 10, 1000):
    hits, sent = page(number)
    print(f"page {number:5d}: right {hits == truth[number * 10 - 10:number * 10]}, hits sent by all shards {sent:6d}")
last = page(999)[0][-1]
hits, sent = after(last)
print(f"page  1000 with a bookmark: right {hits == truth[9990:10000]}, hits sent {sent}")
