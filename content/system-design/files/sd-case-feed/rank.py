# 8.2 News feed and notifications
# Example "rank" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# From candidates to a page: a score for each post, and never two posts of one author in a row.
candidates = [
    # author, hours old, closeness 0..1, likes
    ("asha", 1, 0.9, 12), ("asha", 2, 0.9, 40), ("asha", 3, 0.9, 5),
    ("star", 1, 0.2, 9000), ("star", 6, 0.2, 20000),
    ("carl", 20, 0.8, 3), ("dev", 4, 0.5, 30),
]


def score(post):
    author, hours, closeness, likes = post
    interest = closeness + 0.1 * len(str(likes))       # digits: 10 times the likes count only a little more
    return interest / (hours + 2) ** 0.8               # an old post sinks


ranked = sorted(candidates, key=score, reverse=True)
for post in ranked:
    print(f"{score(post):.3f}  {post[0]:4s} {post[1]:2d} h old, {post[3]:,} likes")

page, rest = [], ranked
while rest:
    pick = next((p for p in rest if not page or p[0] != page[-1][0]), rest[0])
    page.append(pick)
    rest = [p for p in rest if p is not pick]
print("by score:    ", " ".join(p[0] for p in ranked))
print("on the page: ", " ".join(p[0] for p in page))
