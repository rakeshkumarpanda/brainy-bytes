# 1.2 Vulnerability management: CVSS 4.0, EPSS, KEV and fixing what matters first
# Example "ssvc" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A simplified SSVC style decision (CISA uses a fuller tree with Track, Track*, Attend and Act)
def decide(exploitation, automatable, impact):
    if exploitation == "active":
        return "Act" if impact == "high" or automatable else "Attend"
    if exploitation == "poc":
        return "Attend" if automatable and impact == "high" else "Track*"
    return "Track"
cases = [("active", True, "high"), ("active", False, "low"), ("poc", True, "high"), ("poc", False, "high"), ("none", True, "high")]
for e, a, i in cases:
    print(f"exploitation={e:6} automatable={str(a):5} impact={i:4} -> {decide(e, a, i)}")
