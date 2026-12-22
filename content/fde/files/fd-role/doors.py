# 1.1 What a forward deployed engineer is
# Example "doors" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A tiny decision log: score each decision as a one way or two way door, then print the log
import csv, io

UNDO = {"easy": 0, "hard": 2, "never": 4}
REACH = {"me": 0, "team": 1, "org": 2, "all": 3}

def door(undo, hours, reach):
    points = UNDO[undo] + hours / 10 + REACH[reach]
    return ("one way" if points >= 4 else "two way"), points

decisions = [
    ("Use a small charting library in the prototype", "easy", 2, "me"),
    ("Rename columns in the customer's shared database", "hard", 30, "org"),
    ("Delete last year's raw logs to free disk space", "never", 80, "org"),
]
log = io.StringIO()
writer = csv.writer(log)
writer.writerow(["decision", "door", "points"])
for text, undo, hours, reach in decisions:
    kind, points = door(undo, hours, reach)
    writer.writerow([text, kind, round(points, 1)])
print(log.getvalue().strip())
