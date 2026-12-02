# 1.3 Multi agent systems and memory
# Example "compact" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Compaction: when the history is too long, replace the oldest turns with a summary
def summarise(turns):                    # stand in for a model call that writes a short summary
    return "summary of " + ", ".join(t.split(":")[0] for t in turns)

def compact(history, limit_chars, keep_recent):
    size = sum(len(t) for t in history)
    if size <= limit_chars or len(history) <= keep_recent:
        return history
    old, recent = history[:-keep_recent], history[-keep_recent:]
    return [summarise(old)] + recent

history = [f"turn{i}: " + "x" * 40 for i in range(1, 8)]
print("before:", len(history), "turns,", sum(len(t) for t in history), "characters")
after = compact(history, limit_chars=200, keep_recent=2)
for t in after:
    print("  ", t[:60])
