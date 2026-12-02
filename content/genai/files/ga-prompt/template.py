# 1.1 Prompt engineering: clear instructions that work
# Example "template" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A reusable prompt template: fixed instructions, variable parts filled in safely
TEMPLATE = """You are a friendly science teacher for {age} year olds.
Summarise the article inside <article> tags in {n} bullet points, under {words} words in total.
Use only facts from the article. If something is unclear, write "The article does not say."

<article>
{article}
</article>"""

article = "Plants make their own food using sunlight, water and carbon dioxide. This is called photosynthesis."
prompt = TEMPLATE.format(age=12, n=3, words=60, article=article)
print(prompt)
print("\nprompt length:", len(prompt), "characters, about", round(len(prompt) / 4), "tokens")
