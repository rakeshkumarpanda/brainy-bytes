# 2.2 Letting agents run code safely: sandboxes
# Example "astcheck" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Layer 1: look at code before running it. Allow only a small safe subset of Python.
import ast

ALLOWED = (ast.Module, ast.Expr, ast.Assign, ast.Name, ast.Load, ast.Store, ast.Constant, ast.BinOp,
           ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Call, ast.List, ast.For, ast.AugAssign, ast.Compare,
           ast.Gt, ast.Lt, ast.If)
SAFE_CALLS = {"print", "sum", "len", "range", "min", "max", "round"}

def review(code):
    for node in ast.walk(ast.parse(code)):
        if not isinstance(node, ALLOWED):
            return "refused: " + type(node).__name__ + " is not allowed"
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in SAFE_CALLS):
            return "refused: only simple built in calls are allowed"
    return "ok to run"

print(review("sales = [120, 340, 90]\nprint(sum(sales))"))
print(review("import os\nos.remove('data.csv')"))
print(review("open('/etc/passwd').read()"))
