# 8.10 Design ad click counting, top lists, metrics and leaderboards
# Example "top" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Three servers counted songs. Each one sends only its own best three. Who is number one of all?
servers = [{"ant": 90, "bee": 85, "cat": 80, "owl": 79},
           {"dog": 95, "elk": 88, "fox": 84, "owl": 78},
           {"gnu": 92, "hen": 86, "jay": 81, "owl": 77}]


def merge(lists, k=3):
    total = {}
    for counts in lists:
        for song, n in counts:
            total[song] = total.get(song, 0) + n
    return sorted(total.items(), key=lambda s: -s[1])[:k]


best = [sorted(s.items(), key=lambda x: -x[1])[:3] for s in servers]
print("each sends its best 3:", merge(best))
print("each sends everything:", merge([s.items() for s in servers]))

by_song = {}                                     # now each song belongs to one server, chosen by its name
for s in servers:
    for song, n in s.items():
        home = by_song.setdefault(sum(map(ord, song)) % 3, {})
        home[song] = home.get(song, 0) + n
best = [sorted(s.items(), key=lambda x: -x[1])[:3] for s in by_song.values()]
print("divided by song first:", merge(best))
