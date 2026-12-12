# 1.2 The agent loop and its harness
# Example "harness" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A real shaped harness. The fake client returns replies in the same shape as the Claude Messages API.
replies = iter([
    {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "t1", "name": "get_forecast", "input": {"city": "Kochi"}}]},
    {"stop_reason": "end_turn", "content": [{"type": "text", "text": "80% chance of rain. Take an umbrella."}]},
])

def fake_create(messages):              # stands in for client.messages.create(...)
    return next(replies)

def get_forecast(city):
    return {"city": city, "rain_chance": 80}

TOOLS = {"get_forecast": get_forecast}
messages = [{"role": "user", "content": "Do I need an umbrella in Kochi tomorrow?"}]

for turn in range(1, 6):                  # a hard limit on model calls
    reply = fake_create(messages)
    messages.append({"role": "assistant", "content": reply["content"]})
    print("turn", turn, "stop_reason =", reply["stop_reason"])
    if reply["stop_reason"] != "tool_use":
        break
    results = []
    for block in reply["content"]:
        if block["type"] == "tool_use":
            out = TOOLS[block["name"]](**block["input"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": str(out)})
            print("  ran", block["name"], "->", out)
    messages.append({"role": "user", "content": results})

print("answer:", messages[-1]["content"][0]["text"])
print("messages in the list:", len(messages))
