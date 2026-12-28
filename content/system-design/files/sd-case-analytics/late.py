# 8.10 Design ad click counting, top lists, metrics and leaderboards
# Example "late" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Clicks of one ad: (second in which it happened, second in which it reached us). Minutes are closed, late clicks go aside.
clicks = [(5, 6), (31, 33), (58, 61), (64, 65), (55, 72), (90, 91), (40, 200), (130, 131), (118, 140)]
WAIT = 15                                        # seconds that we wait after the end of a minute

live, late = {}, []
for happened, arrived in sorted(clicks, key=lambda c: c[1]):
    minute = happened // 60
    if arrived <= (minute + 1) * 60 + WAIT:
        live[minute] = live.get(minute, 0) + 1   # the minute was still open
    else:
        late.append((minute, arrived))
print("shown on the screen:", live)
print("came too late:      ", late)

final = dict(live)
for minute, _ in late:                           # the nightly count reads everything again
    final[minute] = final.get(minute, 0) + 1
print("on the bill:        ", final)
print("correction:         ", {m: final[m] - live.get(m, 0) for m in final if final[m] != live.get(m, 0)})
