# 1.1 What an AI agent is: from chatbot to coworker
# Example "levels" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# How much does the human do, and how much does the AI do? A simple score for five levels of autonomy.
levels = [
    ("0 chat", "answers one message, no tools"),
    ("1 assistant", "uses one tool when asked"),
    ("2 workflow", "follows steps fixed in code"),
    ("3 agent with approval", "plans its own steps, asks before risky ones"),
    ("4 autonomous agent", "plans and acts alone inside strict limits"),
]
for name, what in levels:
    level = int(name[0])
    ai_share = level * 25                    # 0, 25, 50, 75, 100 percent of the decisions
    bar = "#" * (ai_share // 10)
    print(f"{name:24} {bar:10} AI decides {ai_share:3}%  ({what})")
