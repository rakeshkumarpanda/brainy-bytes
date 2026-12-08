# 2.3 Durable agents: surviving crashes
# Example "replay" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Durable execution by hand: record each finished step, and after a crash replay the record instead of redoing work.
history = {}                                   # survives crashes, for example a database table
side_effects = []                              # what really happened in the world

def step(name, fn):
    if name in history:
        return history[name]                   # replay: return the saved result, do nothing again
    result = fn()
    side_effects.append(name)
    history[name] = result
    return result

def trip(crash_after=None):
    done = []
    for name, fn in [("train", lambda: "PNR 4521"), ("hotel", lambda: "Room 12"), ("charge", lambda: "paid 18,500"), ("email", lambda: "sent")]:
        done.append(step(name, fn))
        if name == crash_after:
            raise RuntimeError("worker crashed after " + name)
    return done

try:
    trip(crash_after="charge")
except RuntimeError as e:
    print(e)
print("result after restart:", trip())
print("real side effects:", side_effects)
