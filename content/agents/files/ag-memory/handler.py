# 1.2 Agent memory
# Example "handler" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A tiny memory tool handler. The model asks for file commands, your code runs them on storage you control.
import posixpath

store = {}

def safe(path):
    clean = posixpath.normpath(path)
    if clean != "/memories" and not clean.startswith("/memories/"):
        raise ValueError("path outside /memories: " + path)
    return clean

def memory(cmd):
    path = safe(cmd["path"])
    if cmd["command"] == "view":
        if path == "/memories":
            return "files: " + ", ".join(sorted(store)) if store else "empty"
        return store.get(path, "The path " + path + " does not exist.")
    if cmd["command"] == "create":
        store[path] = cmd["file_text"]
        return "File created successfully at: " + path
    if cmd["command"] == "str_replace":
        store[path] = store[path].replace(cmd["old_str"], cmd["new_str"], 1)
        return "The memory file has been edited."
    return "Error: unknown command"

print(memory({"command": "view", "path": "/memories"}))
print(memory({"command": "create", "path": "/memories/student.md", "file_text": "Exam: class 10 boards, March"}))
print(memory({"command": "str_replace", "path": "/memories/student.md", "old_str": "March", "new_str": "2 March"}))
print(memory({"command": "view", "path": "/memories/student.md"}))
try:
    memory({"command": "view", "path": "/memories/../../secrets.env"})
except ValueError as e:
    print("blocked:", e)
