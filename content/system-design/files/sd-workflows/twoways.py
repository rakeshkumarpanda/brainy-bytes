# 5.3 Sagas, durable execution, event sourcing and CQRS
# Example "twoways" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

class Bus:
    def __init__(self):
        self.listeners, self.log = {}, []

    def on(self, event, do):
        self.listeners.setdefault(event, []).append(do)

    def send(self, event):
        self.log.append(event)
        for do in self.listeners.get(event, []):
            do()


def dance(kitchen):
    """Choreography: each team listens for one event and says another. Nobody knows the whole."""
    bus = Bus()
    bus.on("order placed", lambda: bus.send("paid"))                  # payment team
    bus.on("paid", lambda: bus.send(kitchen()))                       # kitchen team
    bus.on("cooked", lambda: bus.send("delivered"))                   # courier team
    bus.on("kitchen closed", lambda: bus.send("money returned"))      # payment team again
    bus.send("order placed")
    return " > ".join(bus.log)


def conductor(kitchen):
    """Orchestration: one program knows the way, calls the others and looks at each answer."""
    state = ["order placed", "paid"]
    answer = kitchen()
    state.append(answer)
    if answer == "cooked":
        state.append("delivered")
    elif answer == "kitchen closed":
        state.append("money returned")
    else:
        state.append(f"STOP, I do not know the answer '{answer}'")
    return " > ".join(state)


for name, kitchen in (("a good day", lambda: "cooked"), ("no gas", lambda: "kitchen closed"),
                      ("the kitchen renames its event", lambda: "meal ready")):
    print(name)
    print("  dance:    ", dance(kitchen))
    print("  conductor:", conductor(kitchen))
