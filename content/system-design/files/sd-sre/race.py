# 7.2 SLOs, incidents and postmortems
# Example "race" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two workers bring address plans to DNS, and one of them is slow. A model of the fault, not the real program.
def run(check_when_writing):
    plans = {n: [f"10.0.{n}.1", f"10.0.{n}.2"] for n in (1, 2, 3, 4)}      # plan 4 is the newest
    active = 1                                                             # plan 1 is in use

    # The slow worker takes plan 2. It checks once that this is newer than the active one, and is held up.
    slow = 2
    allowed = slow > active
    print("slow worker : plan 2 is newer than plan", active, "->", allowed)

    active = 4                                                             # the quick worker brings the newest plan
    print("quick worker: plan 4 is active")

    # The slow worker goes on. Its permission is old by now.
    if check_when_writing:
        allowed = slow > active                                            # look again in the same step as the write
    if allowed:
        active = slow
    print("slow worker : writes plan 2" if allowed else "slow worker : plan 2 is refused", "-> active plan", active)

    for n in [n for n in plans if n < 4 - 1]:                              # the quick worker tidies up old plans
        if check_when_writing and n == active:
            continue
        del plans[n]
    print("clean up    : plans left", sorted(plans))
    print("DNS answers :", plans.get(active, "nothing, the record is empty"))


print("checked only at the start")
run(False)
print("checked in the moment of writing")
run(True)
