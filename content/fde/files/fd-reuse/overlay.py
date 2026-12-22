# 6.4 Build vs custom: what to productise and what to throw away
# Example "overlay" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# One artifact, many customers: product defaults plus a small per customer values file, never a fork
DEFAULTS = {
    "tier": "shared",
    "model": {"name": "approved-model-a", "max_tokens": 800},
    "connectors": ["sharepoint"],
    "retention_days": 30,
    "features": {"citations": True, "export_large": False},
}

CUSTOMERS = {
    "bank":     {"tier": "dedicated", "retention_days": 2555, "connectors": ["sharepoint", "dms"]},
    "hospital": {"tier": "onprem", "model": {"name": "approved-open-weights-b"}, "features": {"export_large": True}},
    "retailer": {},
}

ALLOWED = set(DEFAULTS)  # a customer file may only set keys the product knows about

def merge(base, extra):
    out = dict(base)
    for k, v in extra.items():
        if k not in ALLOWED and base is DEFAULTS:
            raise ValueError(f"unknown setting {k}: add an extension point to the product, do not fork")
        out[k] = merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out

for name, values in CUSTOMERS.items():
    cfg = merge(DEFAULTS, values)
    print(f"{name:9s} tier={cfg['tier']:9s} model={cfg['model']['name']:24s} "
          f"retention={cfg['retention_days']:4d}  connectors={','.join(cfg['connectors'])}")

try:
    merge(DEFAULTS, {"custom_sql_patch": "UPDATE ..."})
except ValueError as e:
    print("Rejected:", e)
