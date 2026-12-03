# 2.3 Careers in generative AI
# Example "gaps" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Compare your skills with what a role asks for
role = {"python", "llm apis", "prompting", "rag", "vector databases", "evals", "agents", "docker", "git", "cloud"}
mine = {"python", "git", "prompting", "llm apis", "sql"}

have = sorted(role & mine)
missing = sorted(role - mine)
print("you have:", have)
print("to learn:", missing)
print(f"ready: {len(have)}/{len(role)} = {100 * len(have) // len(role)}%")
