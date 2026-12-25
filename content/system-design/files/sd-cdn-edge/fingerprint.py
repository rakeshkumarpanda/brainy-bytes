# 2.3 CDNs and the edge
# Example "fingerprint" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A file name that contains a hash of the content. New content, new name.
import hashlib

def publish(name, content):
    digest = hashlib.sha256(content.encode()).hexdigest()[:8]
    stem, dot, ending = name.rpartition(".")
    return f"{stem}.{digest}.{ending}"

monday = publish("app.js", "show('hello')")
tuesday = publish("app.js", "show('hello again')")
wednesday = publish("app.js", "show('hello again')")          # released again without a change

for day, name in (("Monday", monday), ("Tuesday", tuesday), ("Wednesday", wednesday)):
    print(f"{day:10s} index.html says <script src=\"/{name}\">")
print("Tuesday needs a new download:", tuesday != monday)
print("Wednesday needs a new download:", wednesday != tuesday)
