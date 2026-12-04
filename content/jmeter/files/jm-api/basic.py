# 2.2 REST API testing with JSON
# Example "basic" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# What the HTTP Authorization Manager sends for Basic login: base64 of user:password
import base64
user, password = "admin", "secret"
value = base64.b64encode(f"{user}:{password}".encode()).decode()
print("Authorization: Basic " + value)
print("decodes back to:", base64.b64decode(value).decode())
