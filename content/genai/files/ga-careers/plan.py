# 2.3 Careers in generative AI
# Example "plan" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Weeks needed for a study plan at a steady pace
import math

stages = {"Python and APIs": 40, "How LLMs work": 30, "Prompting and structured output": 25, "RAG": 45,
          "Agents and MCP": 45, "Evaluation and safety": 35, "Deploy and monitor": 35, "Two portfolio projects": 80}
per_week = 8
total = sum(stages.values())
print("total hours:", total)
print("weeks at", per_week, "hours a week:", math.ceil(total / per_week))
print("months, roughly:", math.ceil(total / per_week / 4.3))
