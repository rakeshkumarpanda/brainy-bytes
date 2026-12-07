# 3.2 Choosing a grant: machines, TVs, phone approvals and service chains
# Example "device" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A device grant, simulated: the TV polls while the person approves on their phone
import itertools

user_code = "WDJB-MJHT"
approved_at_poll = 3
interval = 5                      # seconds the server asked the TV to wait between polls

for poll in itertools.count(1):
    if poll < approved_at_poll:
        print(f"poll {poll} after {poll * interval:>2}s: authorization_pending")
        continue
    print(f"poll {poll} after {poll * interval:>2}s: access token issued")
    break
print("the person typed", user_code, "at the verification page on their own phone")
