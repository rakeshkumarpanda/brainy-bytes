# 8.13 Object oriented design and patterns
# Example "loose" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A lunch card as open data. Three places in the program change it, and each one looks right on its own.
card = {"owner": "Mira", "cents": 1200}

def canteen(card):                      # file canteen.py
    if card["cents"] > 0:
        card["cents"] -= 650

def kiosk(card):                        # file kiosk.py
    if card["cents"] >= 250:
        card["cents"] -= 250

def correction(card, cents):            # file office.py
    card["cents"] += cents

canteen(card)
print("after lunch:       ", card["cents"])
canteen(card)
print("after second lunch:", card["cents"])
correction(card, -900)                  # meant as plus 900
print("after correction:  ", card["cents"])
