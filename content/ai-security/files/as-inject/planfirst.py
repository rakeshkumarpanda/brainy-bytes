# 1.1 Prompt injection defence: containment patterns and layers
# Example "planfirst" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Plan then execute: the plan is fixed BEFORE any untrusted text is read, so the text cannot add new actions
ALLOWED = {"read_email", "summarise", "draft_reply"}

def make_plan(user_request):
    # in a real system a model makes the plan from the user's request only
    return ["read_email", "summarise", "draft_reply"]

def run_plan(plan, proposed_by_model):
    for step in proposed_by_model:
        if step not in plan or step not in ALLOWED:
            print(f"BLOCKED {step}: not in the plan made before reading the email")
        else:
            print(f"ran     {step}")

plan = make_plan("Summarise my latest email and draft a reply")
# imagine the email contained hidden text and the model now also proposes forwarding the inbox
run_plan(plan, ["read_email", "summarise", "forward_inbox", "draft_reply"])
