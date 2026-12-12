# 2.2 Securing agents
# Example "ruleoftwo" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Check an agent design against the Agents Rule of Two: at most two of A, B, C without supervision.
def review(name, untrusted_input, private_data, acts_outside, supervised=False):
    powers = [p for p, on in [("A untrusted input", untrusted_input), ("B private data", private_data),
                               ("C acts or sends outside", acts_outside)] if on]
    if len(powers) == 3 and not supervised:
        verdict = "UNSAFE: remove one power or add a person"
    elif len(powers) == 3:
        verdict = "ok only with human approval"
    else:
        verdict = "ok"
    print(f"{name}: {len(powers)} powers -> {verdict}")

review("web summariser", True, False, False)
review("inbox assistant", True, True, True)
review("inbox assistant + approvals", True, True, True, supervised=True)
review("internal report bot", False, True, True)
