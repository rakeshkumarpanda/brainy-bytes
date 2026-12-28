# 7.2 SLOs, incidents and postmortems
# Example "where" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One minute of a shop, seen from two places. The app server crashed for a part of it.
requests = ["ok"] * 940 + ["slow"] * 20 + ["error"] * 10 + ["refused"] * 30      # refused: nobody was there to answer

seen_by_app = [r for r in requests if r != "refused"]        # a dead program writes no log
seen_by_balancer = requests                                  # it saw everybody who came to the door


def share(good, total):
    return f"{100 * good / total:.2f} percent of {total}"


def is_up(r):
    return r not in ("error", "refused")


print("availability, app log      :", share(sum(map(is_up, seen_by_app)), len(seen_by_app)))
print("availability, load balancer:", share(sum(map(is_up, seen_by_balancer)), len(seen_by_balancer)))
print("good means answered AND quick:", share(requests.count("ok"), len(requests)))
