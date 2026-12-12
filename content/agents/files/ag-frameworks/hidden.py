# 2.2 Choosing an agent framework
# Example "hidden" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# What a framework hides: a one line "agent" call, and the prompt it really sends.
class TinyFramework:
    def __init__(self, role, goal):
        self.role, self.goal = role, goal
    def build_prompt(self, task):
        return (f"You are {self.role}. Your goal: {self.goal}.\n"
                f"Think step by step. Use tools when needed. Reply in JSON.\n"
                f"Task: {task}")
    def run(self, task):
        prompt = self.build_prompt(task)
        return len(prompt.split())

agent = TinyFramework("a senior travel researcher", "find the best value trip")
print("words sent for a 4 word task:", agent.run("Plan a Goa trip"))
print(agent.build_prompt("Plan a Goa trip"))
