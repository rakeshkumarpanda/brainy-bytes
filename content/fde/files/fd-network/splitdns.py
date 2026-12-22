# 4.1 Corporate networks, proxies and certificates
# Example "splitdns" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Split DNS: the same name gives a different answer, or none, depending on which resolver you ask.
PUBLIC_ZONE = {"api.vendor.example": "203.0.113.10", "www.corp.example": "198.51.100.7"}
PRIVATE_ZONE = {"warehouse.corp.example": "10.20.4.15", "proxy.corp.example": "10.20.0.8",
                "www.corp.example": "10.20.1.7"}

def resolve(name, resolver):
    if resolver == "company":
        if name in PRIVATE_ZONE:
            return PRIVATE_ZONE[name], "private zone"
        return PUBLIC_ZONE.get(name), "forwarded to the internet"
    return PUBLIC_ZONE.get(name), "public internet"

names = ["warehouse.corp.example", "www.corp.example", "api.vendor.example"]
for resolver in ["company", "public"]:
    print(f"Asking the {resolver} resolver")
    for name in names:
        ip, where = resolve(name, resolver)
        print(f"  {name:24s} {ip or 'NXDOMAIN, name not found':26s} {where}")
