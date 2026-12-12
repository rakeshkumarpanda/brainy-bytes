# 2.1 Digital identity wallets: verifiable credentials, SD-JWT and the EU wallet
# Example "minimal" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Data minimisation: share only the facts a verifier needs
card = {"name": "Ana Rao", "birth_date": "2001-04-09", "age_over_18": True,
        "address": "12 Lake Rd", "nationality": "IN"}
asks = {
    "cafe selling wine": ["age_over_18"],
    "hotel check in": ["name", "nationality"],
    "bank account": ["name", "birth_date", "address", "nationality"],
}
for who, need in asks.items():
    shown = {k: card[k] for k in need}
    print(f"{who:18} sees {len(shown)} of {len(card)}: {shown}")
