# 2.2 Letting agents run code safely: sandboxes
# Example "budget" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Layer 2: a step budget. A tiny interpreter that stops runaway loops, like a time limit does
def run_limited(program, max_steps):
    env, steps, pc = {"i": 0, "total": 0}, 0, 0
    while pc < len(program):
        steps += 1
        if steps > max_steps:
            return f"stopped after {max_steps} steps (time limit)", env
        op, *args = program[pc]
        if op == "add":
            env[args[0]] += args[1] if isinstance(args[1], int) else env[args[1]]
        elif op == "jump_if_less":
            if env[args[0]] < args[1]:
                pc = args[2]
                continue
        pc += 1
    return "finished in " + str(steps) + " steps", env

count_to_5 = [("add", "i", 1), ("add", "total", "i"), ("jump_if_less", "i", 5, 0)]
forever = [("add", "i", 0), ("jump_if_less", "i", 5, 0)]          # i never grows: an endless loop
print(run_limited(count_to_5, 30))
print(run_limited(forever, 30))
