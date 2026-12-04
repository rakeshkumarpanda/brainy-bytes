# 1.1 Command line runs (CLI mode)
# Example "props" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# One plan, many runs: the plan reads properties with defaults, the command line overrides them
defaults = {"users": "5", "secs": "12", "host": "localhost"}
def P(name, given):                 # like ${__P(name,default)}
    return given.get(name, defaults[name])
for cmd in ([], ["-Jusers=50"], ["-Jusers=200", "-Jsecs=600", "-Jhost=test.shop.local"]):
    given = dict(a[2:].split("=", 1) for a in cmd)
    print(" ".join(["jmeter -n -t steady.jmx"] + cmd))
    print("   users", P("users", given), " secs", P("secs", given), " host", P("host", given))
