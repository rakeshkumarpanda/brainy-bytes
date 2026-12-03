# 1.2 Jailbreaks and content safety: measuring and layering defences
# Example "rates" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Two numbers every safety team watches: attack success rate (ASR) and over refusal rate
harmful_tests = 500       # harmful test requests from an approved eval set
harmful_answered = 22     # the model complied with this many
benign_tests = 1000       # normal requests that look a bit sensitive
benign_refused = 31       # the model wrongly refused this many

asr = harmful_answered / harmful_tests
over = benign_refused / benign_tests
print(f"attack success rate: {asr:.1%}")
print(f"over refusal rate:   {over:.1%}")
print("Goal: push both down. Lowering one often raises the other.")
