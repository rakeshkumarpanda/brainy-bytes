# 1.2 Zero trust principles: never trust, always verify
# Example "lateral" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Castle and moat against zero trust: how far does one stolen laptop get?
servers = ["mail", "files", "payroll", "backups", "build"]
allowed_for_sales_laptop = {"mail", "files"}       # what the job really needs

def reach(model):
    reached = []
    for s in servers:
        if model == "castle":
            reached.append(s)                        # inside the network means trusted
        elif s in allowed_for_sales_laptop:
            reached.append(s)                        # zero trust: each request is checked
    return reached

for model in ["castle", "zero trust"]:
    r = reach(model)
    print(f"{model:10} reaches {len(r)} of {len(servers)}: {', '.join(r)}")
