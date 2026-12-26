# 5.3 Sagas, durable execution, event sourcing and CQRS
# Example "gaps" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

def spend(account, rupees):
    free = account["rupees"] - account["waiting"]
    if free < rupees:
        return "refused"
    account["rupees"] -= rupees
    return "allowed"


def money_seen_too_early():
    a = {"rupees": 100, "waiting": 0}
    a["rupees"] += 700                       # saga 1, step 1: a refund is paid in
    second = spend(a, 500)                   # saga 2 sees the money and spends it
    a["rupees"] -= 700                       # saga 1 fails later and takes the refund back
    return second, a["rupees"]


def old_value_written_back():
    a = {"rupees": 1000, "waiting": 0}
    before = a["rupees"]                     # saga 1 remembers what it found
    a["rupees"] -= 700                       # saga 1, step 1
    spend(a, 100)                            # saga 2 buys something and succeeds
    a["rupees"] = before                     # saga 1 undoes by writing the old value
    return a["rupees"]


def with_a_mark():
    a = {"rupees": 100, "waiting": 0}
    a["rupees"] += 700
    a["waiting"] += 700                      # the money is there, and nobody may use it yet
    second = spend(a, 500)
    a["rupees"] -= 700
    a["waiting"] -= 700
    return second, a["rupees"]


print("seen too early:     saga 2 was", *money_seen_too_early(), "rupees left")
print("old value put back:", old_value_written_back(), "rupees, but 1000 - 100 = 900")
print("with a mark:        saga 2 was", *with_a_mark(), "rupees left")
