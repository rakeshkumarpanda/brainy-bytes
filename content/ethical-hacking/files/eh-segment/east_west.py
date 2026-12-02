# 1.1 Segmentation, firewalls and zero trust: stopping one problem from spreading
# Example "east_west" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Spot new internal (east west) connections that have never been seen before (made up flow logs)
baseline = {("web", "app", 8080), ("app", "db", 5432), ("office", "web", 443), ("admin", "app", 22)}
today = [("web", "app", 8080), ("app", "db", 5432), ("office", "db", 5432), ("office", "office", 445),
         ("web", "app", 8080), ("office", "office", 445), ("office", "office", 445)]
for flow in sorted(set(today)):
    if flow not in baseline:
        n = today.count(flow)
        print(f"NEW: {flow[0]} -> {flow[1]} port {flow[2]} x{n}", "-> investigate" if flow[1] == "db" or n >= 3 else "")
