# 1.3 Workflow or agent: choosing the simplest design
# Example "reliable" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Why fewer, checked steps win: chance a whole run is right
def end_to_end(p, steps, check=0.0):
    per_step = p + (1 - p) * check      # a check catches some errors and fixes them
    return per_step ** steps

for steps in (1, 5, 10, 20):
    print(f"{steps:2} steps: no checks {end_to_end(0.95, steps):.3f}   "
          f"with checks that catch 80% {end_to_end(0.95, steps, 0.8):.3f}")
