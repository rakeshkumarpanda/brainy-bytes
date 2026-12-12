# 1.2 Graders and LLM judges
# Example "swap" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A judge with position bias picks whichever answer comes first more often. Ask twice with the order swapped.
def biased_judge(first, second):
    score = {"A": 7, "B": 8}                 # B is truly a bit better
    bonus = 2                                # but the judge favours the first answer it reads
    return first if score[first] + bonus > score[second] else second

def fair_compare(x, y):
    one = biased_judge(x, y)
    two = biased_judge(y, x)
    return one if one == two else "tie (judge is inconsistent)"

print("A first:", biased_judge("A", "B"))
print("B first:", biased_judge("B", "A"))
print("swapped and combined:", fair_compare("A", "B"))
