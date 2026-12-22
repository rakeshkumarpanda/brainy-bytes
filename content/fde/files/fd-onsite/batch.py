# 1.3 Onsite, travel and ambiguity
# Example "batch" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Context switching across two accounts: count how often you change account in one day, before and after batching
day = ["bank", "clinic", "bank", "clinic", "bank", "bank", "clinic", "bank"]   # one entry per working hour

def switches(hours):
    return sum(1 for a, b in zip(hours, hours[1:]) if a != b)

batched = sorted(day, key=lambda account: account != "bank")   # bank in the morning, clinic after lunch
print("As booked:", " ".join(day))
print("Switches:", switches(day))
print("Batched:  ", " ".join(batched))
print("Switches:", switches(batched))
