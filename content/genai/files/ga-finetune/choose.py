# 1.1 Fine tuning: when and how
# Example "choose" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Prompt, RAG or fine tune: a simple decision helper
def choose(needs_new_facts, facts_change_often, needs_fixed_style, many_examples, prompt_works):
    if prompt_works:
        return "prompt engineering: it already works, keep it simple"
    if needs_new_facts or facts_change_often:
        return "RAG: give the model the facts at question time"
    if needs_fixed_style and many_examples:
        return "fine tune: teach a steady style, format or skill"
    return "improve the prompt with examples first, then collect data"

print(choose(False, False, False, False, True))
print(choose(True, True, False, False, False))
print(choose(False, False, True, True, False))
print(choose(False, False, True, False, False))
