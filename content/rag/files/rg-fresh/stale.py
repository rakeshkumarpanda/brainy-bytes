# 1.1 Keeping the index fresh
# Example "stale" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How many questions get an old answer after an edit, for three ways of updating the index
def next_sync(edit_hour, mode):
    if mode == "nightly at 02:00":
        return 2 if edit_hour < 2 else 26
    if mode == "hourly":
        return int(edit_hour) + 1
    return edit_hour + 1 / 60          # events: about a minute

questions_per_hour = 40
edit = 9.5                              # the refund page changes at 09:30
for mode in ["nightly at 02:00", "hourly", "on every change"]:
    stale_hours = next_sync(edit, mode) - edit
    print(f"{mode:17} stale for {stale_hours:5.2f} h  ->  about {round(stale_hours * questions_per_hour)} old answers")
