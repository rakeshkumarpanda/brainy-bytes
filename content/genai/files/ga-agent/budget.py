# 1.1 AI agents: the loop that thinks and acts
# Example "budget" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Agents cost more than single calls: every step resends the growing conversation
system_and_tools = 2000          # tokens sent on every call
step_tokens = 600                # each step adds a thought, a tool call and a result
steps = 8
total_in = sum(system_and_tools + k * step_tokens for k in range(steps))
print("input tokens over", steps, "steps:", total_in)
print("a single call would send about", system_and_tools + 300, "tokens")
print(f"input cost at $2 per million: ${total_in * 2 / 1e6:.4f}")
