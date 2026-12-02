# 1.2 Detection engineering with Sigma: rules as code, testing, ATT&CK coverage and the Pyramid of Pain
# Example "lifecycle" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Rules age. Decide what to do with each one from its numbers (made up statistics for the last 90 days)
rules = [("office_child_script", 12, 11, 20), ("ps_encoded", 640, 6, 45), ("old_vpn_rule", 0, 0, 400),
         ("log_cleared", 3, 3, 30)]   # name, alerts, true alerts, days since last test
for name, alerts, true, last_test in rules:
    precision = true / alerts if alerts else 0
    if last_test > 180:
        plan = "re-test in the lab or retire"
    elif alerts > 100 and precision < 0.05:
        plan = f"tune: only {precision:.0%} of alerts were real"
    else:
        plan = "keep"
    print(f"{name:20} alerts {alerts:4}, real {true:3} -> {plan}")
