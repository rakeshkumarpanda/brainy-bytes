# 2.1 How agents grew: from Shakey to open standards
# Example "then_now" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Then and now: the same goal handled by a fixed planner and by a language model agent
then = {"plans with": "hand written actions", "understands": "only symbols it was given",
        "new task": "a programmer adds actions"}
now = {"plans with": "a language model", "understands": "plain language goals and documents",
       "new task": "give it a new tool and a description"}
for key in then:
    print(f"{key:12} | 1971: {then[key]:30} | today: {now[key]}")
