# 5.5 Observability, SLOs and cost for a customer deployment
# Example "tokenbudget" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A token budget enforced in code: every model call goes through one guard that refuses to overspend
class BudgetExceeded(Exception):
    pass

class Budget:
    def __init__(self, per_task_tokens, per_day_dollars, price_per_million):
        self.per_task, self.per_day, self.price = per_task_tokens, per_day_dollars, price_per_million
        self.spent_today = 0.0

    def charge(self, task, tokens):
        task["tokens"] += tokens
        cost = tokens / 1_000_000 * self.price
        if task["tokens"] > self.per_task:
            raise BudgetExceeded(f"task {task['id']} passed {self.per_task} tokens")
        if self.spent_today + cost > self.per_day:
            raise BudgetExceeded("daily budget reached")
        self.spent_today += cost

def fake_llm(step):
    # a stand in agent that never decides it is done: the loop a budget must catch
    return {"tokens": 3000, "done": False}

budget = Budget(per_task_tokens=40_000, per_day_dollars=50.0, price_per_million=5.0)
task = {"id": "T-1001", "tokens": 0}
calls = 0
try:
    while True:
        reply = fake_llm(calls)
        budget.charge(task, reply["tokens"])
        calls += 1
        if reply["done"]:
            break
except BudgetExceeded as stop:
    print(f"stopped after {calls} calls: {stop}")
    print(f"spent {budget.spent_today:.3f} dollars on this task, then handed it to a person")
print("an alert alone would have sent an email while the loop kept going")
