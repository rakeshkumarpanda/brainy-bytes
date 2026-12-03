# 1.3 Correlation: carry fresh values
# Example "flow" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Correlation in plain Python: every request uses the value the previous answer gave
import json, secrets
server_csrf = secrets.token_hex(8)                      # the server makes a new csrf for every login page
page = f'<input type="hidden" name="csrf" value="{server_csrf}">'
csrf = page.split('value="')[1].split('"')[0]          # like a Boundary Extractor
print("login with csrf", csrf, "accepted:", csrf == server_csrf)
login = json.loads('{"token": "' + secrets.token_hex(16) + '", "expiresIn": 3600}')
token = login["token"]                                  # like a JSON Extractor with $.token
headers = {"Authorization": "Bearer " + token}
print("next call sends", headers["Authorization"][:15] + "...")
