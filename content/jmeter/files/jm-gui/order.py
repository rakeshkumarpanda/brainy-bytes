# 1.2 A tour of the JMeter GUI: elements, order and scope
# Example "order" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# JMeter's fixed order for one sampler, whatever order the elements sit in the tree
ORDER = ["config", "pre processor", "timer", "SAMPLER", "post processor", "assertion", "listener"]
in_scope = {  # elements that apply to the sampler "Login"
    "assertion": ["Status is 200"], "timer": ["Think 1 s", "Random 0 to 500 ms"],
    "post processor": ["Extract token"], "pre processor": ["Set timestamp"],
}
step = 1
for kind in ORDER:
    for name in (["Login"] if kind == "SAMPLER" else in_scope.get(kind, [])):
        print(step, kind, "->", name)
        step += 1
