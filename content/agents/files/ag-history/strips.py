# 2.1 How agents grew: from Shakey to open standards
# Example "strips" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# STRIPS (1971) in miniature: actions have preconditions and effects, a planner searches for a path to the goal
from collections import deque

ACTIONS = {
    "pick_up_box":  ({"hand_empty", "at_box"}, {"holding_box"}, {"hand_empty"}),
    "walk_to_box":  ({"at_door"}, {"at_box"}, {"at_door"}),
    "walk_to_door": ({"at_box"}, {"at_door"}, {"at_box"}),
    "put_down_box": ({"holding_box", "at_door"}, {"box_at_door", "hand_empty"}, {"holding_box"}),
}

def plan(start, goal):
    queue, seen = deque([(frozenset(start), [])]), set()
    while queue:
        state, path = queue.popleft()
        if goal <= state:
            return path
        if state in seen:
            continue
        seen.add(state)
        for name, (pre, add, delete) in ACTIONS.items():
            if pre <= state:
                queue.append((frozenset((state - delete) | add), path + [name]))

print(plan({"at_door", "hand_empty"}, {"box_at_door"}))
