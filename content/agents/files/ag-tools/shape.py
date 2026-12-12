# 1.1 Designing tools that models use well
# Example "shape" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Shape tool output for a model: short, stable ids, only the fields that matter, and a hint to page
orders = [{"id": f"ORD-{1000 + i}", "item": f"item {i}", "status": "shipped" if i % 3 else "delayed",
           "internal_row": 88123 + i, "warehouse_blob": "x" * 40} for i in range(1, 26)]

def list_orders(status=None, page=1, per_page=5):
    rows = [o for o in orders if status is None or o["status"] == status]
    start = (page - 1) * per_page
    slim = [{"id": o["id"], "item": o["item"], "status": o["status"]} for o in rows[start:start + per_page]]
    more = start + per_page < len(rows)
    return {"orders": slim, "total": len(rows), "next_page": page + 1 if more else None}

print(list_orders(status="delayed"))
print(list_orders(page=5))
