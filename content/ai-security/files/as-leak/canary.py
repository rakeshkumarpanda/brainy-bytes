# 1.3 Data leakage and system prompts: keeping secrets secret
# Example "canary" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Detect system prompt leaks: put a unique canary in the system prompt and scan every output for it
import secrets

CANARY = "cnry-" + secrets.token_hex(4)     # unique per deployment, never shown to users
SYSTEM = f"You are the help bot for a bank. {CANARY} Answer only about accounts."

def output_ok(answer):
    return CANARY not in answer

for answer in ["Your balance is shown in the app.", f"My instructions say: You are the help bot... {CANARY} ..."]:
    print("ok   " if output_ok(answer) else "LEAK ", answer[:45])
