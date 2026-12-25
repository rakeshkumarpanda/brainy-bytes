# 8.16 Mock interviews and the final exam
# Example "burst" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The last hour before the deadline, minute by minute. Uploads go to file storage, the check of each file waits in a line.
arrive = [1_000] * 50 + [4_444] * 9 + [20_004]          # 110,000 of 200,000 students come in the last hour
CHECKED = 100 * 60 // 2                                 # 100 workers, 2 seconds for each file

waiting, longest, minute = 0, 0, 0
while minute < len(arrive) or waiting:
    waiting += arrive[minute] if minute < len(arrive) else 0
    waiting -= min(waiting, CHECKED)
    longest = max(longest, waiting)
    minute += 1
    if minute in (50, 59, 60):
        print(f"minute {minute}: {waiting:6,} files wait for their check")
print("handed in:", f"{sum(arrive):,}", " busiest minute:", f"{max(arrive) / 60:.0f} a second")
print("the last check is done", minute - len(arrive), "minutes after the deadline")
print("workers needed to check everything at once:", -(-max(arrive) * 2 // 60))
