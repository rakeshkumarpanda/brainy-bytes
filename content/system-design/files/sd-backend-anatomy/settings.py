# 6.6 Anatomy of a production service
# Example "settings" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Read the settings once, at the start, and refuse to start when they are wrong.
def load(env):
    problems, out = [], {}
    def take(name, kind=str, default=None, ok=lambda v: True):
        raw = env.get(name, default)
        if raw is None:
            problems.append(f"{name} is missing")
            return
        try:
            value = kind(raw)
        except ValueError:
            problems.append(f"{name} should be {kind.__name__}, got {raw!r}")
            return
        if not ok(value):
            problems.append(f"{name} has the impossible value {value}")
        out[name] = value
    take("DATABASE_URL")
    take("POOL_SIZE", int, "10", lambda v: 1 <= v <= 100)
    take("PAYMENT_TIMEOUT_MS", int, "800", lambda v: v > 0)
    return out, problems

for env in ({"DATABASE_URL": "postgres://app:secret@db/shop", "POOL_SIZE": "20"},
            {"POOL_SIZE": "2O", "PAYMENT_TIMEOUT_MS": "0"}):
    settings, problems = load(env)
    if problems:
        print("refuse to start:")
        for p in problems:
            print("  -", p)
    else:
        shown = {k: ("***" if "URL" in k else v) for k, v in settings.items()}
        print("start with", shown)
