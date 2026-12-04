# 5.1 Tools, projects and careers in performance testing
# Example "pick" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Pick a tool by what matters to your team: a simple weighted score
tools = {            # GUI, no-code, code-first, protocols, open source, built-in cloud
    "JMeter": [3, 3, 1, 3, 3, 1],
    "k6":     [0, 1, 3, 2, 3, 2],
    "Gatling":[0, 1, 3, 2, 2, 2],
    "Locust": [0, 0, 3, 1, 3, 1],
}
needs = [2, 2, 1, 3, 3, 0]   # how much your team cares, 0 to 3
for name, s in tools.items():
    print(f"{name:<8} {sum(a * b for a, b in zip(s, needs)):>3}")
