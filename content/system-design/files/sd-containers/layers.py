# 7.6 Containers and Kubernetes from zero
# Program "layers.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# An image is a pile of thin layers. We build such a pile with the overlay file system of Linux.
import os, shutil, stat, subprocess, tempfile

home = tempfile.mkdtemp(prefix="layers-")

def put(layer, name, text):
    os.makedirs(f"{home}/{layer}", exist_ok=True)
    with open(f"{home}/{layer}/{name}", "w") as f:
        f.write(text)

def show(folder):
    return {n: open(f"{home}/{folder}/{n}").read() for n in sorted(os.listdir(f"{home}/{folder}"))}

put("base", "python", "version 3")
put("base", "readme", "from the base")
put("app", "shop.py", "print('tea')")
put("app", "readme", "from the app")                       # hides the file of the same name below

def container(name):
    for part in ("top", "work", "view"):
        os.makedirs(f"{home}/{name}/{part}")
    options = f"lowerdir={home}/app:{home}/base,upperdir={home}/{name}/top,workdir={home}/{name}/work"
    subprocess.run(["mount", "-t", "overlay", "overlay", "-o", options, f"{home}/{name}/view"], check=True)

try:
    container("one")
    container("two")
    print("container one sees:", show("one/view"))
    with open(f"{home}/one/view/shop.py", "w") as f:
        f.write("print('coffee')")
    os.remove(f"{home}/one/view/python")
    print("after a change and a delete in container one")
    print("  one sees:       ", show("one/view"))
    print("  two still sees: ", show("two/view"))
    print("  the image has:  ", show("app"), show("base"))
    for name in sorted(os.listdir(f"{home}/one/top")):
        kind = "a marker that says deleted" if stat.S_ISCHR(os.lstat(f"{home}/one/top/{name}").st_mode) else "a changed copy"
        print(f"  top layer of one: {name}, {kind}")
finally:
    for name in ("one", "two"):
        subprocess.run(["umount", f"{home}/{name}/view"], capture_output=True)
    shutil.rmtree(home)
