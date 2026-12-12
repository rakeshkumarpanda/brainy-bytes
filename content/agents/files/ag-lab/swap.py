# 2.2 Set up your agent lab: Python, TypeScript, keys and local models
# Example "swap" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# One small interface, many providers. Swap the model without touching the agent.
class ScriptedModel:                       # free, offline, for learning and for tests
    def __init__(self, replies):
        self.replies = list(replies)
    def reply(self, messages):
        return self.replies.pop(0)

class EchoModel:                           # another stand in: repeats the last user message
    def reply(self, messages):
        return "You said: " + messages[-1]["content"]

def ask(model, question):
    messages = [{"role": "user", "content": question}]
    return model.reply(messages)

for model in (ScriptedModel(["The capital of India is New Delhi."]), EchoModel()):
    print(type(model).__name__, "->", ask(model, "What is the capital of India?"))
