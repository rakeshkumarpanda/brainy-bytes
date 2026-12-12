from datetime import date

entry = date(2024, 2, 12)
ransomware = date(2024, 2, 21)
days = (ransomware - entry).days
print("Change Healthcare: entry", entry.isoformat(), "ransomware", ransomware.isoformat())
print("days inside before damage:", days)
for caught_on in (1, 3, 9):
    print(f"caught on day {caught_on}: {days - caught_on} days of warning left")
