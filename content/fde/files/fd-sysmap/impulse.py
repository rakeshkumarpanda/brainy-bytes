# 2.2 Mapping the customer’s systems and data
# Example "impulse" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The Mars Climate Orbiter mistake in four lines: one side wrote pound-force seconds, the other read newton-seconds
LBF_S_TO_N_S = 4.448222  # one pound-force second is about 4.45 newton-seconds

reported = 10.0                    # what the ground software wrote, meant as pound-force seconds
read_as = reported                 # the navigation software took the bare number as newton-seconds
true_value = reported * LBF_S_TO_N_S
print(f"Read as {read_as:.2f} N s, really {true_value:.2f} N s")
print(f"Each push was under counted by a factor of {true_value / read_as:.2f}")
