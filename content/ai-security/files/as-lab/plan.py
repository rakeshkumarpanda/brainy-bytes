# 3.1 Set up your AI security practice lab
# Example "plan" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Plan your lab from your computer's memory (RAM) and free disk space
def plan(ram_gb, disk_gb):
    if ram_gb >= 16:
        model, size = "llama3.1:8b", 4.9
    elif ram_gb >= 8:
        model, size = "llama3.2", 2.0
    else:
        model, size = "llama3.2:1b", 1.3
    libraries = 6.0          # Python, PyTorch, notebooks and the test tools, a rough figure
    need = size + libraries
    ok = disk_gb >= need + 5  # keep 5 GB spare so the computer stays healthy
    return model, need, ok

for ram, disk in [(4, 40), (8, 20), (16, 100), (32, 8)]:
    model, need, ok = plan(ram, disk)
    status = "fits" if ok else "free up disk space first"
    print(f"RAM {ram:2d} GB, disk {disk:3d} GB -> model {model:12s} needs about {need:.1f} GB, {status}")
