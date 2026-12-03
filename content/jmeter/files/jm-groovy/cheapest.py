# 2.1 Groovy scripting with JSR223
# Example "cheapest" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# What the JSR223 PostProcessor below does, written in Python: read the JSON answer and keep the cheapest product
import json
answer = '[{"id": 1, "name": "Blue Pen", "price": 20}, {"id": 6, "name": "Crayons", "price": 99}]'
products = json.loads(answer)                         # Groovy: new JsonSlurper().parseText(prev.getResponseDataAsString())
cheap = min(products, key=lambda p: p["price"])       # Groovy: list.min { it.price }
saved = {"cheapId": str(cheap["id"]), "cheapName": cheap["name"]}   # Groovy: vars.put("cheapId", ...)
print(saved)
