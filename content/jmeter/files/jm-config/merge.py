# 2.2 Configure JMeter: properties, variables, logs and plugins
# Example "merge" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# JMeter loads property files in a fixed order. A later value replaces an earlier one.
# This copies that rule with Python dictionaries.
jmeter_properties = {"users": "1", "summariser.interval": "30"}
user_properties = {"users": "10"}
q_file = {"users": "20", "env": "test"}       # -q env-test.properties
command_line = {"users": "50"}                # -Jusers=50

props = {}
for name, source in [("jmeter.properties", jmeter_properties), ("user.properties", user_properties),
                     ("-q file", q_file), ("-J", command_line)]:
    props.update(source)
    print(f"after {name:17s} users = {props['users']}")
print("final:", props)
