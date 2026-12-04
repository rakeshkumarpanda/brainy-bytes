# 1.2 Extractors: catch values from responses
# Example "jsonpath" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# JSON Extractor ideas in Python: $[*].id with Match No. -1, $[0].name, and a filter on price
import json
products = json.loads('[{"id": 1, "name": "Blue Pen", "price": 20}, {"id": 2, "name": "Notebook", "price": 55}, {"id": 3, "name": "School Bag", "price": 899}]')
ids = [p["id"] for p in products]                       # $[*].id
for i, v in enumerate(ids, 1):
    print(f"id_{i} = {v}")
print("id_matchNr =", len(ids))
print("first =", products[0]["name"])                   # $[0].name
print("cheap =", [p["name"] for p in products if p["price"] < 100])   # $[?(@.price < 100)].name
