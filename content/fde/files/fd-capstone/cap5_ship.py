# 6.7 Capstone: a full simulated engagement
# Example "cap5_ship" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Capstone step 5 of 6: a model version check before release, and the kill switch drill after it.
V1 = {"flood": (48, 50), "water": (45, 50), "glass": (49, 50), "other": (44, 50)}   # the model in production
V2 = {"flood": (49, 50), "water": (46, 50), "glass": (50, 50), "other": (33, 50)}   # the candidate version

def rate(results):
    return sum(p for p, n in results.values()) / sum(n for p, n in results.values())

drop = (rate(V1) - rate(V2)) * 100
print(f"overall: v1 {rate(V1):.0%}, v2 {rate(V2):.0%}, drop {drop:.0f} points")
worst = max(V1, key=lambda s: V1[s][0] / V1[s][1] - V2[s][0] / V2[s][1])
slice_drop = (V1[worst][0] / V1[worst][1] - V2[worst][0] / V2[worst][1]) * 100
print(f"worst slice: {worst}, drop {slice_drop:.0f} points")
print("release v2:", "BLOCKED" if drop > 2 or slice_drop > 5 else "allowed")

# the drill: a wrong urgency rate alert fires one evening, and the on call engineer flips the flag
flags = {"ai_triage": True}
def route(email):
    if not flags["ai_triage"]:
        return "rules queue"            # the fallback the handlers used before the project
    return "ai triage"

timeline = [("18:02", "alert: wrong urgency rate 14 percent in the last hour, limit 10")]
flags["ai_triage"] = False
timeline.append(("18:06", "kill switch: ai_triage set to false, mail goes to the rules queue"))
timeline.append(("18:07", f"check: new email routes to the {route('test email')}"))
timeline.append(("18:30", "status note sent to the claims lead with the next update time"))
for t, what in timeline:
    print(t, what)
