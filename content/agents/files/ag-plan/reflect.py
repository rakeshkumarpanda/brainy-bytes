# 1.3 Planning and reasoning
# Example "reflect" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Reflexion: after a failed try, write a short lesson and give it to the next try.
def attempt(lessons):
    # A stand in for the model: without the lesson it slips on 7 x 8, with the lesson it double checks.
    if any("check multiplication" in lesson for lesson in lessons):
        return 7 * 8
    return 54

lessons = []
for trial in range(1, 4):
    got = attempt(lessons)
    ok = got == 56
    print("trial", trial, "answer", got, "correct" if ok else "wrong")
    if ok:
        break
    lessons.append("check multiplication with a second method")
    print("  reflection saved:", lessons[-1])
