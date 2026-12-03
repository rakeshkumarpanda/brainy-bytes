# 2.2 The AI supply chain: models, packages and tools you did not build
# Example "scan" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Look inside a pickle WITHOUT loading it. Any import of code that is not on an allow list is a red flag.
import pickle, pickletools

class Settings:            # a harmless class, used only to show what an import inside a pickle looks like
    pass

plain = pickle.dumps({"lr": 0.01, "layers": [64, 32]})
with_class = pickle.dumps(Settings())
ALLOWED = set()

def imports_in(blob):
    found, strings = [], []
    for op, arg, _ in pickletools.genops(blob):
        if isinstance(arg, str):
            strings.append(arg)
        if op.name == "GLOBAL":
            found.append(arg.replace(" ", "."))
        if op.name == "STACK_GLOBAL":
            found.append(strings[-2] + "." + strings[-1])
    return [f for f in found if f not in ALLOWED]

print("plain dict pickle imports:", imports_in(plain))
print("class pickle imports:     ", imports_in(with_class))
print("Prefer formats that hold only numbers, such as safetensors, so there is nothing to run.")
