# 2.3 Impact assessments and the AI risk register
# Example "register" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# An AI risk register row: inherent risk before controls, residual risk after, compared with the risk appetite
APPETITE = 6          # scores above this need more treatment or a senior sign off

risks = [
    ("Hiring model rejects a group unfairly", 4, 5, 2, 4),   # name, inherent L, I, residual L, I
    ("Chatbot invents a refund rule", 4, 3, 2, 2),
    ("Prompt injection leaks customer data", 3, 5, 2, 4),
]
for name, l, i, rl, ri in risks:
    inherent, residual = l * i, rl * ri
    status = "accept" if residual <= APPETITE else "treat more or escalate"
    print(f"{name}: {inherent} -> {residual} ({status})")
