# 1.1 Thread groups: shape the crowd of virtual users
# Example "closed" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Closed model: a thread sends the next request only after the last one came back.
# So the request rate depends on how fast the server answers.
threads, think_ms = 10, 1000
for resp_ms in [100, 500, 2000]:
    rate = threads * 1000 / (resp_ms + think_ms)
    print(f"response {resp_ms:4d} ms  ->  {rate:4.1f} requests per second")
print("A slower server gets fewer requests. Real shoppers do not slow down like that.")
