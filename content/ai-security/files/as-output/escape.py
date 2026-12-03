# 2.1 Output handling and RAG security: safe answers from safe sources
# Example "escape" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Model output is untrusted input to the rest of your system: escape it before it goes into a web page
import html

model_answer = 'Your order <b>shipped</b>. <img src="x" onerror="steal()">'
safe = html.escape(model_answer)
print("raw :", model_answer)
print("safe:", safe)
print("The browser now shows the tags as text instead of running them.")
