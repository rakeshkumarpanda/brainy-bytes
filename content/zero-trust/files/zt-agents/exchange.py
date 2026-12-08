user_token = {"sub": "ana", "scope": "calendar:read calendar:write mail:send files:read"}
agent_allowed = {"calendar:read", "mail:draft", "files:read"}
asked = {"calendar:read", "mail:send", "files:read"}

granted = sorted(asked & agent_allowed & set(user_token["scope"].split()))
new_token = {
    "sub": user_token["sub"],              # the person
    "act": {"sub": "agent:week-planner"},  # who is really acting
    "aud": "https://mcp.school.example",   # one server only
    "scope": " ".join(granted),
    "expires_in": 300,
}
for k, v in new_token.items():
    print(f"{k:10} {v}")
print("dropped   ", sorted(asked - set(granted)))
