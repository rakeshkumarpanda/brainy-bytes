# 1.3 Record a script with the HTTP(S) Test Script Recorder
# Example "stale" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Why a recorded login fails on replay: the csrf token is used once, then the server forgets it
server_tokens = set()
def get_login_page(token):
    server_tokens.add(token)
def post_login(token):
    if token in server_tokens:
        server_tokens.discard(token)
        return 200
    return 403

recorded = "a82f579c2f93b905"           # the value saved in the recorded sampler
get_login_page(recorded)                  # during recording
print("while recording:", post_login(recorded))
get_login_page("5d0e9b7c1a2f4e88")        # replay: the server sends a NEW token
print("replay with the old value:", post_login(recorded))
