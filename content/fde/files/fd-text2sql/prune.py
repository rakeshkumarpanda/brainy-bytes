# 3.7 Text-to-SQL on the customer’s warehouse
# Example "prune" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Schema linking and pruning on a made up warehouse: score every table against the question using its name,
# its columns and the description the data team wrote, then send only the best few tables to the model.
TABLES = {
    "sales.orders":        ("order id, customer id, order date, amount, status", "one row per order, status paid or refunded"),
    "sales.customers":     ("customer id, name, region, segment", "one row per customer account"),
    "sales.products":      ("product id, name, category, list price", "the product catalogue"),
    "ops.shipments":       ("shipment id, order id, carrier, shipped date", "one row per parcel sent"),
    "mkt.campaigns":       ("campaign id, channel, budget, start date", "marketing campaigns"),
    "fin.fx_rates":        ("currency, rate, rate date", "daily exchange rates"),
    "hr.payroll":          ("employee id, salary, bank account", "monthly salary payments, restricted"),
    "legacy.ord_bkp_2019": ("ordid, custid, amt", "old backup, do not use"),
}
GLOSSARY = {"revenue": "amount", "client": "customer", "sales": "order", "spend": "amount"}
TOKENS_PER_TABLE = 40          # a made up average for one table's name, columns and description

def words(s):
    out = set()
    for w in s.lower().replace(",", " ").replace(".", " ").replace("_", " ").split():
        out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)     # a crude plural fold
    return out

def link(question, k=2):
    q = words(question)
    q |= {GLOSSARY[w] for w in q if w in GLOSSARY}
    scored = []
    for table, (cols, desc) in TABLES.items():
        if "do not use" in desc or "restricted" in desc:
            continue                                   # never offered to the model at all
        score = 2 * len(q & words(table + " " + cols)) + len(q & words(desc))
        scored.append((score, table))
    scored.sort(reverse=True)
    return [t for s, t in scored[:k] if s > 0], scored

question = "total revenue by client region last month"
keep, scored = link(question)
for s, t in scored:
    print(f"{s:2d}  {t}{'   <- keep' if t in keep else ''}")
print(f"prompt schema: {len(keep) * TOKENS_PER_TABLE} tokens instead of {len(TABLES) * TOKENS_PER_TABLE}")
