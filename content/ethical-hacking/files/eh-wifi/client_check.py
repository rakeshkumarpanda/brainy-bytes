# 2.1 WiFi defence: WPA3, Enterprise certificates, frame protection and rogue detection
# Example "client_check" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Check WiFi client profiles for the settings that stop fake access points (made up exported profiles)
profiles = [
    {"device": "laptop-17", "ssid": "ShopStaff", "eap": "EAP-TLS", "validate_server_cert": True, "server_name": "radius.shop.example", "pmf": "required"},
    {"device": "laptop-22", "ssid": "ShopStaff", "eap": "PEAP-MSCHAPv2", "validate_server_cert": False, "server_name": None, "pmf": "optional"},
    {"device": "phone-05", "ssid": "ShopStaff", "eap": "EAP-TLS", "validate_server_cert": True, "server_name": None, "pmf": "required"},
]
for p in profiles:
    issues = []
    if not p["validate_server_cert"]:
        issues.append("does not check the server certificate")
    if p["validate_server_cert"] and not p["server_name"]:
        issues.append("checks the certificate but not the server name")
    if p["eap"] != "EAP-TLS":
        issues.append(f"uses {p['eap']} (password based), prefer EAP-TLS")
    if p["pmf"] != "required":
        issues.append("frame protection not required")
    print(p["device"], "->", "ok" if not issues else "; ".join(issues))
