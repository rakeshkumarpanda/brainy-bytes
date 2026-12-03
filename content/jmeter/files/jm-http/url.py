# 1.2 HTTP requests and the managers that make JMeter act like a browser
# Example "url" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How JMeter fills an HTTP Request: empty fields come from HTTP Request Defaults
defaults = {"protocol": "http", "server": "localhost", "port": "8080", "path": ""}
sampler = {"protocol": "", "server": "", "port": "", "path": "/api/products"}

final = {k: sampler[k] or defaults[k] for k in defaults}
print(final)
print(f"{final['protocol']}://{final['server']}:{final['port']}{final['path']}")
