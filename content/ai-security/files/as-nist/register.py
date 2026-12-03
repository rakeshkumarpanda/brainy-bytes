# 1.2 The NIST AI Risk Management Framework: Govern, Map, Measure, Manage
# Example "register" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A small AI risk register for the Map function: score likelihood and impact from 1 to 5, then sort
risks = [
    ("Chatbot gives wrong refund policy", 4, 3),
    ("Prompt injection through uploaded files", 3, 4),
    ("Training data includes personal data without a lawful basis", 2, 5),
    ("Model is slow at peak times", 3, 1),
]
for name, likely, impact in sorted(risks, key=lambda r: r[1] * r[2], reverse=True):
    print(likely * impact, name)
