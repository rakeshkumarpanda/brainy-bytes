# 2.3 Agent Skills and AGENTS.md
# Example "names" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# The naming rules from the Agent Skills specification.
import re

def check_name(name, folder):
    problems = []
    if not 1 <= len(name) <= 64:
        problems.append("must be 1 to 64 characters")
    if not re.fullmatch(r"[a-z0-9-]+", name):
        problems.append("only lowercase letters, digits and hyphens")
    if name.startswith("-") or name.endswith("-"):
        problems.append("no hyphen at the start or end")
    if "--" in name:
        problems.append("no double hyphens")
    if name != folder:
        problems.append("must match the folder name")
    return problems or ["ok"]

for name, folder in [("pdf-forms", "pdf-forms"), ("PDF-Forms", "PDF-Forms"), ("pdf--forms", "pdf--forms"), ("notes", "release-notes")]:
    print(name.ljust(12), check_name(name, folder))
