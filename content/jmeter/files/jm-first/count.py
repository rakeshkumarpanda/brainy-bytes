# 2.1 Your first test plan: build it, debug it and run it for real
# Example "count" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How many samples will the first plan make?
threads, loops, samplers = 5, 2, 2
print("samples:", threads * loops * samplers)
# and roughly how long will it take, with a 1 s think time after each iteration?
iteration_s = 0.05 + 1.0
print("about", round(5 + loops * iteration_s, 1), "seconds including a 5 s ramp-up")
