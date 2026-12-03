# 2.2 The secure AI lifecycle: from design to retirement
# Example "mapping" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Map one team's practices to the four areas of the NCSC and CISA guidelines to spot gaps
areas = {"secure design": ["threat model", "abuse cases"],
         "secure development": ["supply chain checks", "documented data sources"],
         "secure deployment": ["endpoint auth", "incident plan"],
         "secure operation and maintenance": ["monitoring", "update process"]}
team_does = {"threat model", "supply chain checks", "endpoint auth", "monitoring", "documented data sources"}

for area, practices in areas.items():
    missing = [p for p in practices if p not in team_does]
    print(area.ljust(34), "complete" if not missing else "missing: " + ", ".join(missing))
