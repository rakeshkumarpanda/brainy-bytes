# 3.4 The customer AI app skeleton
# Example "chargeback" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Gateway policies: a pinned primary model, a fallback when it fails,
# a token quota per team and a cost line per team at the end of the month.
PRICE_PER_1K = {"primary-2026-06": 0.010, "fallback-small-2026-03": 0.002}   # example prices, not real ones
QUOTA = {"claims": 30000, "marketing": 8000}                                  # tokens per day

def call_provider(model, outage):
    return model not in outage            # True means the call worked

def route(team, tokens, used, outage):
    if used.get(team, 0) + tokens > QUOTA[team]:
        return None, "over quota"
    for model in ["primary-2026-06", "fallback-small-2026-03"]:
        if call_provider(model, outage):
            used[team] = used.get(team, 0) + tokens
            return model, "ok" if model.startswith("primary") else "fallback"
    return None, "all providers down"

used, bill = {}, {}
calls = [("claims", 12000, set()), ("claims", 9000, {"primary-2026-06"}), ("marketing", 6000, set()),
         ("marketing", 4000, set()), ("claims", 8000, set()), ("claims", 4000, set())]
for team, tokens, outage in calls:
    model, status = route(team, tokens, used, outage)
    if model:
        bill[team] = bill.get(team, 0) + tokens / 1000 * PRICE_PER_1K[model]
    print(f"{team:9s} {tokens:6d} tokens -> {status:12s} {model or '-'}")
for team, cost in bill.items():
    print(f"chargeback {team:9s} {used[team]:6d} tokens  {cost:.3f} (example currency)")
