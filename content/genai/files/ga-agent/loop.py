# 1.1 AI agents: the loop that thinks and acts
# Example "loop" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A tiny agent: a scripted "model" decides actions, real Python tools run them, the loop feeds results back
import ast, operator
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

def calc(node):                                   # a safe calculator: never eval() text from a model
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](calc(node.left), calc(node.right))
    raise ValueError("only numbers and + - * / are allowed")

def calculator(expr):
    try:
        return str(calc(ast.parse(expr, mode="eval").body))
    except (ValueError, SyntaxError) as e:
        return f"error: {e}"

FARES = {("Pune", "Mumbai"): 375}                 # made up demo data
def search_fares(src, dst):
    return f"one ticket costs {FARES[(src, dst)]} rupees" if (src, dst) in FARES else "no fare found"

TOOLS = {"calculator": calculator, "search_fares": search_fares}
script = iter([                                     # what a model might decide, one step at a time
    ("search_fares", {"src": "Pune", "dst": "Mumbai"}),
    ("calculator", {"expr": "375 * 3"}),
    ("final", "Three tickets cost 1125 rupees."),
])

history, MAX_STEPS = [], 5
for step in range(1, MAX_STEPS + 1):
    action, arg = next(script)
    if action == "final":
        print("final answer:", arg)
        break
    result = TOOLS[action](**arg)
    history.append((action, arg, result))
    print(f"step {step}: {action}({arg}) -> {result}")
else:
    print("stopped: step limit reached")
print(calculator("__import__('os')"))             # a malicious "expression" is refused
