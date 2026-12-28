# 7.7 Compute, autoscaling and cost
# Example "bytes" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# What one answer costs on its way, before and after packing it.
import gzip, json

orders = [{"order_id": 100000 + i, "status": "delivered", "city": "Pune", "total_cents": 1999 + i * 7} for i in range(60)]
plain = json.dumps(orders).encode()
small = [{"order_id": o["order_id"], "status": o["status"]} for o in orders]      # what the list on the phone really shows

per_month = 50_000_000                       # answers per month
out, nat, zones = 0.09, 0.045, 0.02          # dollars per GB, AWS N. Virginia, 25 December 2026
sizes = {"everything, plain": len(plain),
         "everything, gzip": len(gzip.compress(plain, mtime=0)),
         "two fields, gzip": len(gzip.compress(json.dumps(small).encode(), mtime=0))}
for name, size in sizes.items():
    gb = size * per_month / 1e9
    print(f"{name}: about {size / 1000:.1f} KB, {gb:.0f} GB per month, to the internet {gb * out:.0f} dollars")
gb = len(plain) * per_month / 1e9
print(f"the plain one through a NAT gateway and between two zones as well: {gb * (out + nat + zones):.0f} dollars")
