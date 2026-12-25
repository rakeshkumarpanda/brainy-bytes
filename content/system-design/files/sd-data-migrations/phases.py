# 7.4 Changing data while the system runs
# Example "phases" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Four versions of a program share one table. Which of them may run side by side, and how far back can we go?
#            name of the version        reads        writes
VERSIONS = {"v1 knows only name     ": ("name", ("name",)),
            "v2 writes both         ": ("name", ("name", "full")),
            "v3 reads the new one   ": ("full", ("name", "full")),
            "v4 forgets the old one ": ("full", ("full",))}
names = list(VERSIONS)


def missing(writer, reader):
    """a row is written by one version and read by another: is the value there?"""
    row = {column: "Asha" for column in VERSIONS[writer][1]}
    return VERSIONS[reader][0] not in row


print("may both run at the same time?")
for a, b in [(0, 1), (1, 2), (2, 3), (0, 2), (0, 3), (1, 3)]:
    bad = missing(names[a], names[b]) or missing(names[b], names[a])
    print(f"  {names[a][:2]} with {names[b][:2]}: {'no, a value would be missing' if bad else 'yes'}")

print("the version on the left has written rows. Who can still read them?")
for w in names:
    print(f"  {w}", " ".join(r[:2] + (" no " if missing(w, r) else " yes") for r in names))
