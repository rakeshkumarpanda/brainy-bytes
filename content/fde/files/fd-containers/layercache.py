# 5.1 Containers and Kubernetes for customer installs
# Example "layercache" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# How the Docker build cache decides: once one layer changes, every layer after it is rebuilt
NAIVE = [
    ("FROM python:3.12", "base", 1000),
    ("WORKDIR /app", None, 0),
    ("COPY . .", "code deps", 5),
    ("RUN pip install -r requirements.txt", None, 150),
    ('CMD ["python", "app.py"]', None, 0),
]
SMART = [
    ("FROM python:3.12-slim", "base", 130),
    ("WORKDIR /app", None, 0),
    ("COPY requirements.txt .", "deps", 1),
    ("RUN pip install -r requirements.txt", None, 150),
    ("COPY app/ ./app", "code", 5),
    ("USER 10001", None, 0),
    ('CMD ["python", "-m", "app"]', None, 0),
]

def build(layers, changed):
    dirty, rebuilt_mb = False, 0
    for line, watch, mb in layers:
        if watch and changed in watch.split():
            dirty = True
        if dirty:
            rebuilt_mb += mb
        print(f"  {'REBUILT' if dirty else 'cached ':7s} {mb:5d} MB  {line}")
    return rebuilt_mb

for name, layers in (("Naive Dockerfile", NAIVE), ("Deps first Dockerfile", SMART)):
    print(name, "after a one line code change:")
    print("  rebuilt", build(layers, "code"), "MB")
