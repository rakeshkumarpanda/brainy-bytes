# 1.3 Correlation: carry fresh values
# Example "spot" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Find dynamic values: compare two recordings of the same steps and list the values that changed
first  = {"csrf": "9f3a61c0e2b4d785", "username": "asha", "token": "5be1c0a4", "cartId": "C1a2b3c4d", "productId": "1"}
second = {"csrf": "07d2e9b6a1c34f50", "username": "asha", "token": "e90c7d12", "cartId": "C9f8e7d6c", "productId": "1"}
for name in first:
    same = first[name] == second[name]
    print(f"{name:10} {'same, can stay fixed' if same else 'CHANGED, correlate it'}")
