# 3.2 Demos that land
# Example "preflight" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A demo preflight checker. Each check looks at the laptop and returns pass or the fix to make.
laptop = {"seed": True, "cache": False, "screen_width": 1024, "video": True,
          "notifications": True, "model_ok": True, "data_ok": True}

CHECKS = [
    ("Demo data seeded", lambda l: l["seed"], "run reset_demo.py"),
    ("Offline answers cached", lambda l: l["cache"], "run the warm up script on a good network"),
    ("Page fits the projector", lambda l: l["screen_width"] >= 1280, "zoom to 80 percent, test at 1024 wide"),
    ("Backup recording ready", lambda l: l["video"], "copy the recording to the desktop"),
    ("Notifications off", lambda l: not l["notifications"], "turn on do not disturb"),
    ("Model or stub answers", lambda l: l["model_ok"], "switch to the stub with DEMO_OFFLINE=1"),
    ("Customer agreed the data shown", lambda l: l["data_ok"], "email the sponsor the screen list"),
]

fixes = []
for name, test, fix in CHECKS:
    if test(laptop):
        print(f"PASS  {name}")
    else:
        print(f"FIX   {name}: {fix}")
        fixes.append(name)
print(f"{len(fixes)} fixes before the room fills")
