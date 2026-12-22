# 4.1 Corporate networks, proxies and certificates
# Example "ssegap" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A streamed answer passes through a proxy that closes any connection that stays silent too long.
# Times are made up seconds. The model thinks quietly before it streams, which looks idle to the proxy.
IDLE_LIMIT = 60

def deliver(events, heartbeat=None):
    sent = sorted(events)
    if heartbeat:
        end = sent[-1][0]
        sent = sorted(sent + [(t, ": keep-alive") for t in range(heartbeat, end, heartbeat)])
    last, seen = 0, []
    for t, text in sent:
        if t - last > IDLE_LIMIT:
            return seen, f"cut at {last + IDLE_LIMIT}s, the proxy closed an idle connection"
        last = t
        if not text.startswith(":"):
            seen.append(text)
    return seen, "complete"

events = [(2, "Reading the claim."), (75, "Checking the policy."), (80, "Answer: covered.")]
for beat in [None, 15]:
    seen, result = deliver(events, beat)
    label = "no heartbeat" if beat is None else f"comment line every {beat}s"
    print(f"{label:24s} user saw {len(seen)} of {len(events)} parts, {result}")
