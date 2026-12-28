# 1.5 The design interview method
# Example "order" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Scans of one parcel in the order in which they reach us. One comes twice, and one comes late.
arrivals = [
    ("e1", "08:00", "accepted in Pune"),
    ("e2", "14:10", "left Pune"),
    ("e4", "19:45", "out for delivery"),
    ("e4", "19:45", "out for delivery"),      # the scanner got no answer and sent it again
    ("e5", "20:30", "delivered"),
    ("e3", "18:20", "arrived in Mumbai"),     # this scanner had no network for two hours
]

# The simple way: count every message and let the newest message win.
count, status = 0, None
for event_id, scanned_at, text in arrivals:
    count += 1
    status = text
print("by arrival:  ", count, "scans, status:", status)

# The careful way: one row per event id, and the time of the scan decides.
rows, latest = {}, ("", None)
for event_id, scanned_at, text in arrivals:
    if event_id in rows:
        continue
    rows[event_id] = (scanned_at, text)
    latest = max(latest, (scanned_at, text))
print("by scan time:", len(rows), "scans, status:", latest[1])
