# 2.1 Workflow patterns
# Example "chain" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Prompt chaining with a gate: step 1 makes an outline, plain code checks it, step 2 writes from it.
def llm_outline(topic):                    # stand in for a model call
    return ["Why water matters", "Where homes waste water", "Five easy savings", "Teach your family"]

def gate(outline):                         # plain code, not a model
    problems = []
    if not 3 <= len(outline) <= 5:
        problems.append("need 3 to 5 headings")
    if len(set(outline)) != len(outline):
        problems.append("duplicate headings")
    return problems

def llm_write(outline):                    # stand in for a second model call
    return " ".join("[" + h + "]" for h in outline)

outline = llm_outline("saving water at home")
issues = gate(outline)
print("outline:", outline)
print("gate:", "pass" if not issues else issues)
if not issues:
    print("post:", llm_write(outline))
