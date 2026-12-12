# 1.2 Zero trust network access: from VPNs to per app access, SASE and microsegmentation
# Example "reach" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# What a stolen password reaches: a flat VPN versus per app access
network = {"mail": "10.0.1.5", "wiki": "10.0.1.9", "payroll": "10.0.2.4", "backup": "10.0.3.7", "domain-controller": "10.0.0.2"}

def vpn_reach(user):
    return sorted(network)                       # inside the network, every host answers

def ztna_reach(user, entitlements):
    return sorted(entitlements.get(user, []))    # only the apps this person may use, one at a time

entitlements = {"ana": ["mail", "wiki"]}
print("VPN  reach for ana:", vpn_reach("ana"))
print("ZTNA reach for ana:", ztna_reach("ana", entitlements))
print("hosts hidden by ZTNA:", len(network) - len(ztna_reach("ana", entitlements)))
