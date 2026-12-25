# 6.9 Testing distributed systems
# Example "flaky" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Tests that fail now and then without a reason. How often is the whole run red although the code is right?
def red(tests, flaky, tries=1):
    """flaky: chance that a healthy test fails once. tries: a test may be repeated."""
    return 1 - (1 - flaky ** tries) ** tests

print("tests    0.15% flaky   1% flaky   1% with a second try")
for tests in (10, 100, 1000, 10_000):
    print(f"{tests:6,d} {red(tests, 0.0015):12.1%} {red(tests, 0.01):10.1%} {red(tests, 0.01, 2):12.1%}")
