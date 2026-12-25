# 7.2 SLOs, incidents and postmortems
# Example "minutes" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Four faults a month. Where do the minutes go, and which habit gives the most back?
faults = 4
stages = {"notice": 12, "answer": 8, "find the cause": 35, "repair": 15}      # minutes of a usual fault
month = 30 * 24 * 60


def show(name, stages, faults=4):
    lost = faults * sum(stages.values())
    print(f"{name:34s} {sum(stages.values()):3d} min each, {lost:3d} a month, available {1 - lost / month:.3%}")


show("today", stages)
show("half as many faults", stages, faults=2)
show("a good alarm", {**stages, "notice": 2})
first_repair = {"notice": 12, "answer": 8, "take the change back": 6}
show("undo first, search later", first_repair)
show("both habits", {**first_repair, "notice": 2})
