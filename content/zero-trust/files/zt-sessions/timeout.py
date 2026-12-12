LIMITS = {"AAL2": (24 * 60, 60), "AAL3": (12 * 60, 15)}   # (total minutes, idle minutes)

def status(aal, started, last_active, now):
    total, idle = LIMITS[aal]
    if now - started >= total:
        return "sign in again: session too old"
    if now - last_active >= idle:
        return "sign in again: idle too long"
    return "ok"

for aal, s, a, n in [("AAL2", 0, 500, 530), ("AAL2", 0, 1430, 1440), ("AAL3", 0, 100, 120), ("AAL3", 0, 700, 710)]:
    print(aal, f"started {s}, active {a}, now {n} ->", status(aal, s, a, n))
