# 3.4 The customer AI app skeleton
# Example "gateway" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The request path of a customer AI app, end to end, with a stub model.
# redact -> prompt from config -> model -> schema check -> policy rule -> trace line
import io, json, re

PROMPTS = {"refund-v3": "You answer airline refund questions using ONLY this policy: {policy}\n"
                        "Reply as JSON with keys intent, answer, promise.\nCustomer: {message}"}
POLICY = "Bereavement fares must be requested before travel. No refunds after travel."
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

def redact(text):
    found = EMAIL.findall(text)
    for i, e in enumerate(found, 1):
        text = text.replace(e, f"[EMAIL_{i}]")
    return text, len(found)

def fake_llm(prompt, mood):
    if mood == "broken":
        return "Sure! You can get a refund."
    promise = "refund" if mood == "invents" else "none"
    answer = ("Yes, apply within 90 days after travel for a refund." if mood == "invents"
              else "Bereavement fares must be requested before travel, so this trip cannot be refunded.")
    return json.dumps({"intent": "refund", "answer": answer, "promise": promise})

def schema_ok(raw):
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not {"intent", "answer", "promise"} <= data.keys():
        return None
    return data

def policy(data, travelled):
    if data["promise"] == "refund" and travelled:
        return {"answer": "I cannot promise a refund. " + POLICY + " A colleague will contact you.",
                "handoff": True}
    return {"answer": data["answer"], "handoff": False}

def handle(message, mood, travelled, log):
    clean, n = redact(message)
    prompt = PROMPTS["refund-v3"].format(policy=POLICY, message=clean)
    raw = fake_llm(prompt, mood)
    data = schema_ok(raw)
    if data is None:
        out, rule = {"answer": "Sorry, I could not answer that. A colleague will help.", "handoff": True}, "schema_fail"
    else:
        out = policy(data, travelled)
        rule = "blocked_promise" if out["handoff"] else "pass"
    log.write(json.dumps({"prompt": "refund-v3", "model": "stub", "redacted": n, "rule": rule}) + "\n")
    return out

log = io.StringIO()
msg = "I'm jo@example.com, my dad died. Can I get a bereavement refund for the flight I took?"
for mood in ["good", "invents", "broken"]:
    print(mood, "->", handle(msg, mood, travelled=True, log=log)["answer"])
print("trace file:")
print(log.getvalue().strip())
