# 3.8 Agents and MCP inside the enterprise
# Example "saga" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Agent writes that are safe to retry and possible to undo: an idempotency key per action,
# a dry run that only prints the plan, and compensating actions run in reverse when a step fails.
DONE = {}                       # idempotency key -> stored result

def act(key, name, fail=False):
    if key in DONE:
        print(f"  {name:20s} already done, same result returned ({DONE[key]})")
        return DONE[key]
    if fail:
        raise RuntimeError(f"{name} failed: CRM timeout")
    DONE[key] = f"{name}-ok"
    print(f"  {name:20s} done")
    return DONE[key]

PLAN = [("credit note", "void credit note"), ("email customer", "send correction email"),
        ("update CRM", "restore previous CRM value")]

def run(order, dry_run=False, fail_at=None):
    if dry_run:
        print("dry run, nothing changes:", " -> ".join(s for s, _ in PLAN))
        return
    finished = []
    try:
        for i, (step, undo) in enumerate(PLAN):
            act(f"{order}:{step}", step, fail=(i == fail_at))
            finished.append((f"{order}:{step}", undo))
    except RuntimeError as e:
        print(" ", e, "-> compensate in reverse")
        for key, undo in reversed(finished):
            print(f"  {undo}")
            DONE.pop(key)               # undone, so a later retry may do it again

run("order-7", dry_run=True)
print("first try:")
run("order-7", fail_at=2)
print("the agent retries the same order:")
run("order-7")
run("order-7")
