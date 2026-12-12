# 1.1 One agent or many
# Example "teamcost" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# One agent or a team? A tiny cost model for a research task split into parts.
CHAT = 1.0                      # tokens of a plain chat, as the unit
def single(parts):
    minutes = 4 * parts                     # one part after another
    tokens = 4 * CHAT * (1 + parts / 4)     # agents use about 4x a chat, a bit more per part
    return minutes, round(tokens, 1)

def team(parts):
    minutes = 4 + 4                         # plan, then all helpers at once, then combine
    tokens = 15 * CHAT * (parts / 5)        # Anthropic saw about 15x a chat for its research system
    return minutes, round(tokens, 1)

for parts in [1, 3, 5, 8]:
    s, t = single(parts), team(parts)
    print(f"{parts} parts | single: {s[0]:>2} min, {s[1]:>4}x | team: {t[0]} min, {t[1]:>4}x")
