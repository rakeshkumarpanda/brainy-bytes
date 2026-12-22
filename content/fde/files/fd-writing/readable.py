# 1.6 Writing for customers and your own team
# Example "readable" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A small readability check: long sentences and likely passive voice, the two things busy readers trip on
import re

TEXT = """The firewall change was requested on Monday. It is expected that approval will be given by the
security team at some point next week, after which the motor claims feed can be connected and the tests that
were planned can be run. We need your approval by Friday."""

sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", TEXT.replace("\n", " ")) if s.strip()]
PASSIVE = re.compile(r"\b(is|are|was|were|be|been|being)\s+\w+ed\b")
for s in sentences:
    words = len(s.split())
    flags = []
    if words > 20:
        flags.append(f"long ({words} words)")
    if PASSIVE.search(s):
        flags.append("passive: " + PASSIVE.search(s).group(0))
    print(f"{words:2d} words  {', '.join(flags) or 'ok'}")
avg = sum(len(s.split()) for s in sentences) / len(sentences)
print(f"Average sentence length: {avg:.1f} words. Aim for under 20.")
