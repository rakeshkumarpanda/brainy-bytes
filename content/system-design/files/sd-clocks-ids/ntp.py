# 4.2 Time, order and unique ids
# Example "ntp" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How a computer asks for the time. The server is right, our clock is 300 ms behind.
def ask(there, inside, back, our_error=-300):
    """All in ms. Returns what the computer calculates from its four readings."""
    true = 10_000                                  # the true time when we ask
    t1 = true + our_error                          # our clock, when the question leaves
    t2 = true + there                              # clock of the server, when it arrives
    t3 = t2 + inside                               # clock of the server, when the answer leaves
    t4 = t3 + back + our_error                     # our clock, when the answer arrives
    travel = (t4 - t1) - (t3 - t2)
    offset = ((t2 - t1) + (t3 - t4)) / 2
    return t1, t2, t3, t4, travel, offset

print("  there  back      t1     t2     t3     t4   travel   correction   still wrong by")
for there, back in [(20, 20), (100, 100), (20, 100), (10, 210)]:
    t1, t2, t3, t4, travel, offset = ask(there, 5, back)
    print(f"{there:7d}{back:6d}{t1:8d}{t2:7d}{t3:7d}{t4:7d}{travel:9d}{offset:13.0f}{300 - offset:17.0f} ms")

print()
for ppm in (20, 50, 200):
    print(f"a clock that is {ppm:3d} millionths too fast gains {ppm * 86400 / 1000:7.1f} ms a day, "
          f"{ppm * 30 / 1000:4.1f} ms in 30 seconds")
