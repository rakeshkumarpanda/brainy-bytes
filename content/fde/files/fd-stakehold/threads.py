# 1.4 Stakeholders, champions and hard conversations
# Example "threads" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Single threaded accounts: count the people you have a working relationship with, by team, and flag the risk
contacts = {  # account: list of (person, team, last talked, in days ago)
    "Made up insurer": [("Ana", "claims", 3), ("Ben", "claims", 40), ("Cara", "IT", 5), ("Dev", "finance", 12)],
    "Made up hospital": [("Dr Lee", "wards", 2)],
    "Made up retailer": [("Eli", "stores", 8), ("Fay", "stores", 9)],
}

for account, people in contacts.items():
    warm = [(n, t) for n, t, days in people if days <= 30]      # talked in the last month
    teams = {t for _, t in warm}
    if len(warm) <= 1:
        risk = "HIGH: single threaded, one move or resignation ends the relationship"
    elif len(teams) == 1:
        risk = "MEDIUM: several people, but all in one team"
    else:
        risk = "low"
    print(f"{account:17s} {len(warm)} warm contacts in {len(teams)} team(s)  risk {risk}")
