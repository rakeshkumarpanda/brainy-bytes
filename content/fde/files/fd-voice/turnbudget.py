# 3.9 Voice agents and realtime systems
# Example "turnbudget" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A turn latency budget for a cascade voice agent: from the moment the caller stops talking
# to the first sound of the reply. Every number is a made up example measured in a test call.
STAGES = [  # (stage, milliseconds at p50, milliseconds at p95)
    ("endpointing wait", 500, 700),
    ("speech to text final", 150, 300),
    ("model first token", 350, 900),
    ("text to speech first audio", 150, 250),
    ("network and telephony", 100, 200),
]
TARGET_MS = 1500        # the budget agreed with the customer for this use case, an example

p50 = sum(s[1] for s in STAGES)
p95 = sum(s[2] for s in STAGES)          # adding p95s is pessimistic, and safe for a budget
for name, a, b in STAGES:
    print(f"{name:28s} {a:4d} ms  {b:4d} ms  {'#' * (b // 50)}")
print(f"{'total':28s} {p50:4d} ms  {p95:4d} ms  target {TARGET_MS} ms")
worst = max(STAGES, key=lambda s: s[2] - s[1])
print("over budget at p95" if p95 > TARGET_MS else "within budget", "| widest spread:", worst[0])
