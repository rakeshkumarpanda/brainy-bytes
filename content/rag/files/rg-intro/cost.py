# 1.1 What RAG is and why language models need it
# Example "cost" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Rough monthly cost of putting a whole 2,000 page manual in every prompt, against RAG with 5 chunks
pages, tokens_per_page = 2000, 500
questions_per_month = 30_000
price_per_million_input_tokens = 3.00      # an example price in US dollars, check your provider

whole = pages * tokens_per_page
rag = 5 * 400 + 200                          # 5 chunks of about 400 tokens plus the question and instructions
for name, tokens in [("whole manual", whole), ("RAG, 5 chunks", rag)]:
    dollars = tokens * questions_per_month / 1_000_000 * price_per_million_input_tokens
    print(f"{name:14s} {tokens:>9,} tokens per question  about ${dollars:>10,.2f} a month")
