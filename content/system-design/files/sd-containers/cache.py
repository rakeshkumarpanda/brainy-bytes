# 7.6 Containers and Kubernetes from zero
# Example "cache" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The name of a layer is a fingerprint of the instruction, of the files it uses and of everything below it.
import hashlib

def build(steps, files, cache):
    below, report = "", []
    for text, uses in steps:
        content = "".join(files[f] for f in uses)
        name = hashlib.sha256((below + text + content).encode()).hexdigest()[:8]
        report.append((text, name, "cache" if name in cache else "built"))
        cache.add(name)
        below = name
    return report

files = {"requirements.txt": "flask", "shop.py": "print('tea')"}
steps = [("FROM python:3.13-slim", []), ("COPY requirements.txt .", ["requirements.txt"]),
         ("RUN pip install -r requirements.txt", []), ("COPY . .", ["requirements.txt", "shop.py"])]
cache = set()
for change in ("first build", "new line in shop.py", "new library"):
    if change == "new line in shop.py":
        files["shop.py"] = "print('coffee')"
    if change == "new library":
        files["requirements.txt"] = "flask redis"
    print(change)
    for text, name, how in build(steps, files, cache):
        print(f"  {name}  {how}  {text}")
