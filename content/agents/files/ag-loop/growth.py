# 1.2 The agent loop and its harness
# Example "growth" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Every model call resends the whole list. How fast does the input grow?
fixed = 1500          # system prompt + tool definitions, sent every time
per_step = 400        # one tool call plus its result
total = 0
for step in range(1, 9):
    sent = fixed + per_step * (step - 1)
    total += sent
    print(f"call {step}: sends {sent:5} tokens, running total {total:6}")
