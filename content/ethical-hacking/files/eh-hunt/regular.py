# 1.3 Threat hunting: hypotheses, PEAK, stacking, regular check ins and turning hunts into detections
# Example "regular" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Hunting for regular check ins: very even gaps between connections look automated (made up proxy times, seconds)
import statistics

flows = {("LAPTOP-22", "updates.vendor.example"): [0, 3600, 7300, 10800, 14500],
         ("LAPTOP-31", "cdn.newsite.example"): [0, 300, 601, 899, 1200, 1501, 1800, 2099],
         ("LAPTOP-40", "mail.company.example"): [0, 40, 400, 410, 2000, 2600]}
for (host, dest), times in flows.items():
    gaps = [b - a for a, b in zip(times, times[1:])]
    mean, sd = statistics.mean(gaps), statistics.pstdev(gaps)
    cv = sd / mean                                   # coefficient of variation: small means very regular
    flag = "LOOK CLOSER" if cv < 0.1 and len(gaps) >= 5 else ""
    print(f"{host} -> {dest:24} gaps ~{mean:5.0f}s  cv {cv:.2f}  {flag}")
print("Updaters are regular too, so a low cv is a lead to check, not proof. LAPTOP-22 has too few gaps to judge.")
