# 1.2 RAG end to end: from question to cited answer
# Example "cite" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Check an answer's citations: every [n] must point at a source that was actually given
import re

def check_citations(answer, n_sources):
    cited = [int(x) for x in re.findall(r"\[(\d+)\]", answer)]
    if not cited:
        return "no citations: cannot be checked"
    bad = [c for c in cited if not 1 <= c <= n_sources]
    return f"bad citation numbers {bad}" if bad else f"cites sources {sorted(set(cited))}"

print(check_citations("You can borrow 3 books for 14 days [1].", 2))
print(check_citations("The fine is 2 rupees per day [3].", 2))
print(check_citations("Libraries are usually open in the morning.", 2))
