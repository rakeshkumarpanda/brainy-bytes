# 1.1 Designing tools that models use well
# Example "poka" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Poka-yoke: make mistakes hard. Absolute paths, enums and checked ranges instead of free text
from pathlib import PurePosixPath

ALLOWED_ROOT = PurePosixPath("/workspace")

def read_file(path: str) -> str:
    p = PurePosixPath(path)
    if not p.is_absolute():
        return "error: use an absolute path such as /workspace/notes.txt"
    if ".." in p.parts or ALLOWED_ROOT not in (p, *p.parents):
        return "error: only files under /workspace may be read"
    return f"(contents of {p})"

for path in ("notes.txt", "/workspace/notes.txt", "/workspace/../etc/passwd", "/etc/passwd"):
    print(f"{path:28} -> {read_file(path)}")
