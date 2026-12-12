# 1.2 The tool loop in depth: parallel calls, retries and side effects
# Example "parallel" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# One reply with three independent tool calls. Compare one by one with all at once (a simulated clock)
calls = [("t1", "weather", 0.8), ("t2", "flights", 2.5), ("t3", "hotels", 1.8)]   # id, tool, seconds

sequential = sum(sec for _, _, sec in calls)
parallel = max(sec for _, _, sec in calls)
print(f"one by one: {sequential:.1f} s   all at once: {parallel:.1f} s")

# every result goes back in ONE user message, each tied to its tool_use id
results = [{"type": "tool_result", "tool_use_id": cid, "content": f"{tool} ok"} for cid, tool, _ in calls]
message = {"role": "user", "content": results}
print(len(message["content"]), "tool_result blocks in one message:", [r["tool_use_id"] for r in results])
