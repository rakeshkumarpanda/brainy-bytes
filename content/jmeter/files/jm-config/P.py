# 2.2 Configure JMeter: properties, variables, logs and plugins
# Example "P" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# ${__P(name,default)} returns the property, or the default when it is not set.
def P(props, name, default=""):
    return props.get(name, default)

props = {"users": "4", "loops": "3"}
print("users:", P(props, "users", "2"))
print("loops:", P(props, "loops", "1"))
print("ramp :", P(props, "ramp", "1"), "(not set, default used)")
