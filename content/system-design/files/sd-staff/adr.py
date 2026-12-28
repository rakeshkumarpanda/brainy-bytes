# 8.15 Staff level design
# Example "adr" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Small check for a folder of decision records, to run on every change. The records are shortened to what the check needs.
records = [
    dict(no=1, title="Use PostgreSQL for orders", status="accepted", replaces=None, bad_news=True),
    dict(no=2, title="Send mails from the web server", status="superseded", replaces=None, bad_news=True),
    dict(no=3, title="Send mails through a queue", status="accepted", replaces=2, bad_news=True),
    dict(no=4, title="Keep sessions in Redis", status="accepted", replaces=None, bad_news=False),
    dict(no=6, title="One repository for all services", status="accepted", replaces=1, bad_news=True),
]

def problems(records):
    by_no = {r["no"]: r for r in records}
    found = []
    for want, r in enumerate(records, start=1):
        if want not in by_no:
            found.append(f"{want}: the number is missing. Was a record deleted?")
    for r in records:
        if not r["bad_news"]:
            found.append(f"{r['no']}: only good consequences are listed")
        old = by_no.get(r["replaces"])
        if old and old["status"] != "superseded":
            found.append(f"{r['no']} replaces {old['no']}, but {old['no']} still says {old['status']}")
    return found

for line in problems(records):
    print(line)
valid = [r["title"] for r in records if r["status"] == "accepted"]
print(len(valid), "decisions claim to be valid today")
