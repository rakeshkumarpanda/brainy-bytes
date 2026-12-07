# 2.2 Set up your agent lab: Python, TypeScript, keys and local models
# Example "check" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Check your lab: which keys are set (never print a whole key) and which Python you run
import os, sys, platform

def mask(value):
    return value[:7] + "..." + value[-4:] if value and len(value) > 12 else ("set" if value else "missing")

print("Python", sys.version.split()[0], "on", platform.system() or "the browser")
for name in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OLLAMA_HOST"):
    print(f"{name:18} {mask(os.environ.get(name, ''))}")
