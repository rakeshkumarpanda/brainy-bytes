# 8.8 Design video streaming and file sync
# Example "abr" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Three players watch the same film over the same bad line. Each piece lasts 4 seconds.
LINE = [7, 7, 5, 1, 1, 1, 7, 7, 1, 1, 7]              # megabit per second while piece number n is loading
SIZES = [1, 2.5, 5]                                      # megabit for each second of film


def stubborn(speed, buffer):
    return 5


def by_speed(speed, buffer):
    return max([s for s in SIZES if s <= 0.8 * speed], default=SIZES[0])


def by_buffer(speed, buffer):
    return SIZES[0] if buffer < 8 else SIZES[1] if buffer < 14 else SIZES[2]


def watch(choose):
    buffer, speed, stop, shown = 0, 0, 0, []
    for n, line in enumerate(LINE):
        size = choose(speed, buffer)
        load = 4 * size / line                           # seconds until the piece is here
        if n:                                            # the wait before the first picture is not counted
            stop += max(0, load - buffer)
            buffer = max(0, buffer - load)
        buffer = min(buffer + 4, 20)
        speed = line
        shown.append(size)
    return stop, shown


for choose in (stubborn, by_speed, by_buffer):
    stop, shown = watch(choose)
    print(f"{choose.__name__:9} stands still {stop:4.1f} s, average {sum(shown) / len(shown):.1f} megabit")
    print("         ", *shown)
