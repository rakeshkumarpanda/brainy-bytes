# 3.2 Secure design, integrity, logging and safe error handling (OWASP A06, A08, A09, A10:2025)
# Example "sri" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Subresource Integrity: pin the exact bytes of a script loaded from another server
import hashlib, base64

script = b"console.log('chart library v1.2.3');\n"     # pretend file content
digest = base64.b64encode(hashlib.sha384(script).digest()).decode()
print(f'<script src="https://cdn.example/chart.js" integrity="sha384-{digest}" crossorigin="anonymous"></script>')

changed = script + b"// one extra line added on the CDN\n"
digest2 = base64.b64encode(hashlib.sha384(changed).digest()).decode()
print("hash still matches after a change?", digest == digest2, "-> the browser refuses to run the changed file")
