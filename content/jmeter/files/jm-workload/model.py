# 2.1 Workload models: users, mix, pacing and arrivals
# Example "model" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# From business numbers to a JMeter workload with Little's Law
peak_orders_per_hour = 1800          # from analytics: the busiest hour of the year
pages_per_order = 6                  # home, search, product, cart, login, order
response_s = 0.4                     # expected response time per page
think_s = 5.0                        # time a person reads before the next click

requests_per_s = peak_orders_per_hour * pages_per_order / 3600
users = requests_per_s * (response_s + think_s)
pacing_s = pages_per_order * (response_s + think_s)
print("requests per second :", requests_per_s)
print("users (threads)     :", round(users, 1))
print("one journey takes   :", pacing_s, "seconds")
print("journeys per user/h :", round(3600 / pacing_s, 1))
