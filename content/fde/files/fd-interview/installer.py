# 6.6 FDE interviews and the decomposition round
# Example "installer" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The learning round: you are handed a small library you have never seen and asked to extend it.
# The library below installs packages one by one. The task: install in waves, where a wave holds every package
# whose dependencies are already installed, and stop with a clear message on a dependency loop.
PACKAGES = {  # made up packages and what each depends on
    "app": ["web", "db"], "web": ["http", "json"], "db": ["driver"],
    "http": [], "json": [], "driver": [],
}

def install(name, done):
    """Library code you were given: installs one package. Do not change it."""
    done.append(name)

def install_waves(packages):
    done, waves = [], []
    left = dict(packages)
    while left:
        wave = sorted(p for p, deps in left.items() if all(d in done for d in deps))
        if not wave:
            raise ValueError(f"dependency loop among: {', '.join(sorted(left))}")
        for p in wave:          # in the real library each wave could run in parallel
            install(p, done)
            del left[p]
        waves.append(wave)
    return waves

for i, wave in enumerate(install_waves(PACKAGES), 1):
    print(f"wave {i}: {', '.join(wave)}")
try:
    install_waves({"a": ["b"], "b": ["a"]})
except ValueError as e:
    print("loop check:", e)
