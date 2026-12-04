# 1.2 HTTP requests and the managers that make JMeter act like a browser
# Example "cache" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# A browser keeps files it already has. So does the HTTP Cache Manager (one cache per thread).
cache = {}
def get(url, loop):
    if url in cache:
        return f"loop {loop}: {url} from cache, no request"
    cache[url] = "file"
    return f"loop {loop}: {url} downloaded"

for loop in [1, 2, 3]:
    for url in ["/", "/static/shop.css", "/static/logo.svg"]:
        if url == "/":
            print(f"loop {loop}: / downloaded (the page itself is not cached here)")
        else:
            print(get(url, loop))
