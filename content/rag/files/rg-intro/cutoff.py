# 1.1 What RAG is and why language models need it
# Example "cutoff" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Why a model alone is not enough: it only knows what it saw before its training cutoff
model_memory = {"capital of india": "New Delhi", "speed of light": "about 300,000 km per second"}
fresh_documents = {"today's canteen menu": "Paneer rice and dal", "exam date": "14 March"}

for question in ["capital of india", "exam date"]:
    if question in model_memory:
        print(question, "->", model_memory[question], "(from training)")
    elif question in fresh_documents:
        print(question, "->", fresh_documents[question], "(retrieved from your documents)")
    else:
        print(question, "-> not known")
