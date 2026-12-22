# 5.5 Observability, SLOs and cost for a customer deployment
# Example "burnrate" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Multiwindow burn rate alerts on made up per minute counts, with the starting values from the Google SRE Workbook
SLO = 0.999
BUDGET = 1 - SLO                       # 0.1 percent of requests may fail over 30 days
RULES = [  # (long window min, short window min, burn rate, what to do)
    (60, 5, 14.4, "page"),             # 2 percent of the month's budget in 1 hour
    (360, 30, 6, "page"),              # 5 percent in 6 hours
    (4320, 360, 1, "ticket"),          # 10 percent in 3 days
]

# the last 3 days as runs of minutes: (minutes, requests a minute, errors a minute).
# Normal traffic fails 0.1 percent, then a bad deploy 40 minutes ago fails 3 percent.
history = [(4320 - 40, 1000, 1), (40, 1000, 30)]

def ratio(window):
    reqs = errs = 0
    for minutes, r, e in reversed(history):     # walk back from now
        take = min(minutes, window)
        reqs, errs, window = reqs + take * r, errs + take * e, window - take
        if window == 0:
            break
    return errs / reqs

for long_w, short_w, rate, action in RULES:
    long_burn, short_burn = ratio(long_w) / BUDGET, ratio(short_w) / BUDGET
    fires = long_burn >= rate and short_burn >= rate
    print(f"{long_w:5d} min window burn {long_burn:5.1f}, {short_w:3d} min window burn {short_burn:5.1f}"
          f"  line {rate:4.1f}  -> {action.upper() if fires else 'quiet'}")
