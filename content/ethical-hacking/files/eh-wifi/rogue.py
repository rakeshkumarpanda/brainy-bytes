# 2.1 WiFi defence: WPA3, Enterprise certificates, frame protection and rogue detection
# Example "rogue" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Rogue and evil twin detection: compare access points heard over the air with the approved list (made up scan)
APPROVED = {  # BSSID (radio address) -> (network name, channel)
    "aa:bb:cc:00:00:01": ("ShopStaff", 1),
    "aa:bb:cc:00:00:02": ("ShopStaff", 6),
    "aa:bb:cc:00:00:03": ("ShopGuest", 11),
}
heard = [("aa:bb:cc:00:00:01", "ShopStaff", 1, "WPA3"), ("aa:bb:cc:00:00:02", "ShopStaff", 6, "WPA3"),
         ("de:ad:00:11:22:33", "ShopStaff", 6, "OPEN"), ("aa:bb:cc:00:00:03", "ShopGuest", 11, "OWE"),
         ("12:34:56:78:9a:bc", "CafeNextDoor", 3, "WPA2")]
our_names = {name for name, _ in APPROVED.values()}
for bssid, ssid, ch, sec in heard:
    if bssid in APPROVED:
        status = "approved"
    elif ssid in our_names:
        status = f"ALERT: unknown radio using our name {ssid!r} ({sec}) - possible evil twin"
    else:
        status = "neighbour, ignore"
    print(f"{bssid}  {ssid:13} ch{ch:<3} {status}")
