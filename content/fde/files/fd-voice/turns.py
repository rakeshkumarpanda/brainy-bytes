# 3.9 Voice agents and realtime systems
# Example "turns" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A turn taking state machine driven by a timestamped event stream. Text stands in for audio:
# 'speech' events carry the words the speech to text heard, 'silence' events carry how long it lasted.
ENDPOINT_MS = 600        # silence this long ends the caller's turn (an example setting)

events = [
    (0, "speech", "I want to move my"), (900, "silence", 300), (1200, "speech", "delivery to Friday"),
    (2100, "silence", 650), (2750, "agent_says", "Sure. Which address should we deliver to on Friday"),
    (3300, "speech", "the office one"),      # the caller talks over the agent: a barge-in
    (4000, "silence", 700),
]

state, heard = "listening", []
for t, kind, value in events:
    if kind == "speech":
        if state == "speaking":
            print(f"{t:5d} ms  BARGE-IN: stop the voice at once, keep listening")
        state = "listening"
        heard.append(value)
        print(f"{t:5d} ms  caller: {value}")
    elif kind == "silence":
        if value >= ENDPOINT_MS and state == "listening":
            state = "thinking"
            print(f"{t:5d} ms  {value} ms of silence >= {ENDPOINT_MS}: end of turn -> '{' '.join(heard)}'")
            heard = []
        else:
            print(f"{t:5d} ms  {value} ms pause, the caller is still talking")
    elif kind == "agent_says":
        state = "speaking"
        print(f"{t:5d} ms  agent starts speaking: {value}")
print("final state:", state)
