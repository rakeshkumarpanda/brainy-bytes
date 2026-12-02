# 2.1 WiFi defence: WPA3, Enterprise certificates, frame protection and rogue detection
# Example "deauth" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Count deauthentication frames per minute from a wireless sensor (made up counts) and flag floods
counts = {"09:00": 2, "09:01": 1, "09:02": 0, "09:03": 340, "09:04": 512, "09:05": 3}
baseline = sorted(counts.values())[len(counts) // 2]     # the median as a simple normal level
for minute, n in counts.items():
    flag = n > max(20, 10 * baseline)
    print(f"{minute}  deauth frames {n:4}", "-> ALERT: possible forced disconnects, check Protected Management Frames" if flag else "")
