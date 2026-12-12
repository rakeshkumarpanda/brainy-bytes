# 1.1 What edge AI is: AI on the device in your hand
# Example "cost" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Economics: what does the cloud bill look like when millions of phones each ask many times a day?
users = 2_000_000
calls_per_user_per_day = 30
cost_per_1000_calls = 0.40          # dollars, a made up cloud price for a small vision model

daily = users * calls_per_user_per_day / 1000 * cost_per_1000_calls
print(f"Cloud bill per day:  ${daily:,.0f}")
print(f"Cloud bill per year: ${daily * 365:,.0f}")
print("On the device the user's phone does the work, so this bill is close to zero.")
print("You pay instead in engineering time to make the model small and fast.")
