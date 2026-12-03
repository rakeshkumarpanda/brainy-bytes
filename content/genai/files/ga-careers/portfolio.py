# 2.3 Careers in generative AI
# Example "portfolio" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Score portfolio project ideas: does each one show what employers look for
SIGNALS = ["solves a real problem", "has evals", "deployed with a link", "handles failures", "clear readme"]
projects = {
    "Chat with my PDF (tutorial copy)": ["clear readme"],
    "Bus timetable helper for my city": ["solves a real problem", "deployed with a link", "clear readme"],
    "Exam doubt bot with RAG and evals": ["solves a real problem", "has evals", "deployed with a link", "handles failures", "clear readme"],
}
for name, shows in sorted(projects.items(), key=lambda kv: -len(kv[1])):
    print(f"{len(shows)}/5  {name}")
    for s in SIGNALS:
        if s not in shows:
            print("        add:", s)
