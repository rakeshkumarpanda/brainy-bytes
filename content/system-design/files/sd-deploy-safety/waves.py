# 7.3 Changing code and settings safely
# Example "waves" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A release walks through 24 cells. How many people meet a fault that shows itself only after some hours?
cells = 24


def walk(waves, first_bake, bake, shows_after):
    """returns (cells reached, hours until we stop) or the full journey if nothing is found in time"""
    clock = reached = 0
    for i, size in enumerate(waves):
        reached += size
        wait = first_bake if i == 0 else bake
        if clock + wait >= shows_after:               # the first cell has been running since hour 0
            return reached, shows_after, True
        clock += wait
    return reached, clock, False


plans = {
    "all cells at once     ": ([24], 0, 0),
    "waves, 1 h between    ": ([1, 1, 2, 4, 8, 8], 1, 1),
    "waves, 12 h then 4 h  ": ([1, 1, 2, 4, 8, 8], 12, 4),
}
print("plan                    journey   fault shows after:  1 h      6 h      20 h")
for name, (waves, first, bake) in plans.items():
    journey = walk(waves, first, bake, 10 ** 9)[1]
    cellsHit = []
    for hours in (1, 6, 20):
        reached, _, _ = walk(waves, first, bake, hours)
        cellsHit.append(f"{reached:3d}/{cells}")
    print(f"{name}  {journey:4d} h                      " + "   ".join(cellsHit))
