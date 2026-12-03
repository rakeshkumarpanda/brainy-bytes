# 2.1 Logic controllers: model what real users do
# Example "count" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Count samples of the journey for 4 users and 3 loops
users, loops = 4, 3
login = users                       # Once Only: once per user
browse = users * loops * 2          # Home and Product list
detail = users * loops * 2          # Loop Controller of 2
search = users * loops * 50 // 100  # Throughput Controller 50 % (shared by all threads)
cart = users * loops                # If Controller true every time
random_pick = users * loops         # one of two
print("samplers:", login + browse + detail + search + cart + random_pick)
print("plus one Transaction Controller sample per Browse:", users * loops)
