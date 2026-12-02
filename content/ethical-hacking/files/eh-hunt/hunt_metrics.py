# 1.3 Threat hunting: hypotheses, PEAK, stacking, regular check ins and turning hunts into detections
# Example "hunt_metrics" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Measure the hunting programme by what it improves, not by how many intruders it finds (made up quarter)
hunts = [("lotl admin tools", "incident", 1), ("regular check ins", "hygiene", 1), ("autostart entries", "hygiene", 1),
         ("rare parent child", "none", 0), ("new domains", "detection", 2), ("odd sign in times", "detection", 1)]
new_rules = sum(r for _, outcome, r in hunts if outcome in ("detection", "incident"))
improved = sum(1 for _, outcome, _ in hunts if outcome != "none")
print(f"hunts: {len(hunts)}, hunts that improved something: {improved}, new detection rules: {new_rules}")
print(f"incidents found: {sum(1 for _, o, _ in hunts if o == 'incident')}")
