# 4.3 Consistency: what readers may expect
# Example "score" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The score of one football match, written goal by goal. Which answers may a reader get, and from which guarantee?
goals = ["home", "away", "home", "home", "away"]
history = [(0, 0)]
for team in goals:
    home, away = history[-1]
    history.append((home + 1, away) if team == "home" else (home, away + 1))
print("the true history:", "  ".join(f"{h}:{a}" for h, a in history))

now = len(history) - 1
seen = 4                                       # this reader has already seen the state after goal 4
homes = {h for h, a in history}
aways = {a for h, a in history}

allowed = {
    "strong":            [history[now]],
    "at most 2 behind":  history[now - 2:],
    "monotonic":         history[seen:],
    "prefix":            history,
    "eventual":          sorted((h, a) for h in homes for a in aways),
}
for name, scores in allowed.items():
    print(f"{name:17s} {len(scores):2d} possible:", " ".join(f"{h}:{a}" for h, a in scores))
never = [s for s in allowed["eventual"] if s not in history]
print("scores that never existed:", " ".join(f"{h}:{a}" for h, a in never))
