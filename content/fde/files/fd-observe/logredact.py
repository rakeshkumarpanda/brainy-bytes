# 5.5 Observability, SLOs and cost for a customer deployment
# Example "logredact" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Structured JSON logs with redaction: emails and card-like numbers are masked, the prompt is kept only as a hash
import json, logging, re, hashlib, sys

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CARD = re.compile(r"\b\d(?:[ -]?\d){12,15}\b")

def redact(text):
    return CARD.sub("[CARD]", EMAIL.sub("[EMAIL]", text))

class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {"level": record.levelname, "msg": redact(record.getMessage()), "service": "fde-assistant"}
        for key in ("trace_id", "tenant", "model", "tokens_in", "tokens_out", "latency_ms"):
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        if hasattr(record, "prompt"):   # never log the raw prompt at a customer: keep a fingerprint to match cases
            entry["prompt_sha"] = hashlib.sha256(record.prompt.encode()).hexdigest()[:12]
        return json.dumps(entry)

log = logging.getLogger("fde")
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log.addHandler(handler)
log.setLevel(logging.INFO)

log.info("answered ticket from jane.doe@acme.example", extra={"trace_id": "4bf92f35", "tenant": "acme", "model": "made-up-large",
         "tokens_in": 1800, "tokens_out": 240, "latency_ms": 2300, "prompt": "Customer says card 4111 1111 1111 1111 was charged twice"})
log.warning("card 4111-1111-1111-1111 failed validation", extra={"trace_id": "a3ce929d", "tenant": "acme"})
