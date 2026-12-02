# 1.1 Evaluating LLM applications
# Example "judge" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A pretend LLM judge with a rubric, and a check for position bias
RUBRIC = {"polite": ["sorry", "please", "thank"], "has_next_step": ["will", "within", "days"], "no_blame": ["your fault"]}

def judge(answer):
    a = answer.lower()
    score = 0
    score += 4 if any(w in a for w in RUBRIC["polite"]) else 0
    score += 4 if any(w in a for w in RUBRIC["has_next_step"]) else 0
    score += 2 if not any(w in a for w in RUBRIC["no_blame"]) else 0
    return score

A = "Sorry about the delay. We will send a new parcel within 2 days."
B = "It is your fault for giving the wrong address."
print("A:", judge(A), "B:", judge(B))

def pairwise(first, second):            # a biased judge that likes whatever comes first on ties
    return "first" if judge(first) >= judge(second) else "second"

print(pairwise(A, A + " "), "/", pairwise(A + " ", A), " <- a tie always goes to the first one")
print("Fix: ask twice with the order swapped, and count a win only if both agree.")
